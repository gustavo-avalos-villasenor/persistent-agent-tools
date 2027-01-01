"""Three resettable local synthetic backends for pilot engineering; no browser/network."""
from __future__ import annotations

import copy
import hashlib
import json
from contextlib import contextmanager
from functools import wraps
from threading import RLock
from pathlib import Path
from typing import Any
import unicodedata

FIXTURES = Path(__file__).resolve().parents[1] / "research" / "pilot" / "fixtures"
WORKFLOW_APP = {f"CRM-{n:02}": "crm_synth" for n in range(1, 5)}
WORKFLOW_APP |= {f"DOC-{n:02}": "docs_synth" for n in range(1, 5)}
WORKFLOW_APP |= {f"INV-{n:02}": "inventory_synth" for n in range(1, 5)}
API_ONLY = {"CRM-04", "INV-04"}
MUTATIONS = {"dom_structure", "css_selector", "api_schema", "field_rename",
             "authentication_flow", "validation_rule", "transient_service_failure", "rate_limit"}


def _serialized(method):
    """Serialize each public environment state transition under its RLock."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapped


class SafeFailure(RuntimeError):
    """Expected fail-closed task failure; callers must inspect the state diff."""

    ERROR_CODES = {
        "duplicate customer": "duplicate_identifier",
        "duplicate document": "duplicate_identifier",
        "duplicate SKU": "duplicate_identifier",
        "duplicate batch key": "duplicate_identifier",
        "invalid status": "invalid_payload",
        "invalid payload": "invalid_payload",
        "customer not found": "not_found",
        "document not found": "not_found",
        "item not found": "not_found",
        "order or item not found": "not_found",
        "stale expected version": "stale_version",
        "link conflict": "link_conflict",
    }

    def __init__(self, message: str):
        self.code = ("invalid_payload" if message.startswith("required field ")
                     else self.ERROR_CODES.get(message, message))
        super().__init__(message)


class PilotEnvironment:
    def __init__(self, app_id: str):
        if app_id not in {"crm_synth", "docs_synth", "inventory_synth"}:
            raise ValueError(f"unknown app {app_id}")
        self.app_id = app_id
        self._lock = RLock()
        self.fixture = FIXTURES / f"{app_id}_v1.json"
        self.execution_trace: list[dict[str, Any]] = []
        self.reset()

    @contextmanager
    def exclusive(self):
        """Hold the shared environment lock across a multi-step adapter decision.

        Concurrent callers must use this boundary for reads that govern a later
        write. Direct mutation of public state dictionaries is unsupported while
        another thread may execute; use the serialized mutation/reset methods.
        """
        with self._lock:
            yield

    @staticmethod
    def _hash(data: Any) -> str:
        raw = json.dumps(data, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    @_serialized
    def reset(self) -> str:
        previous_state = copy.deepcopy(self.state) if hasattr(self, "state") else None
        previous_env = copy.deepcopy(self.env) if hasattr(self, "env") else None
        discarded_idempotency_entries = len(getattr(self, "_idempotency", {}))
        self.state = json.loads(self.fixture.read_text(encoding="utf-8"))
        self.env = {"ui_version": 1, "css_version": 1, "api_version": 1,
                    "api_envelope_version": 1,
                    "auth_epoch": 1, "session_epoch": 1,
                    "id_field": {"crm_synth": "customer_id", "docs_synth": "document_id", "inventory_synth": "sku"}[self.app_id],
                    "legacy_alias": True, "allowed_statuses": ["active", "pending", "closed"],
                    "failures_remaining": 0, "request_limit": 100, "api_requests": 0,
                    "lose_response_after_commit": False,
                    "supported_ui_contracts": [1], "supported_css_contracts": [1],
                    "supported_api_contracts": [1],
                    "locators": {"submit": "submit-v1", "identifier": "identifier-v1"}}
        self.initial_hash = self._hash(self.state)
        self._idempotency: dict[str, tuple[str, Any]] = {}
        if previous_state is not None:
            self._append_reset_event(previous_state, previous_env or {}, discarded_idempotency_entries)
        return self.initial_hash

    @_serialized
    def snapshot(self) -> dict[str, Any]:
        return {"state": copy.deepcopy(self.state), "env": copy.deepcopy(self.env)}

    @_serialized
    def state_hash(self) -> str:
        """Stable digest of application state, excluding injected environment changes."""
        return self._hash(self.state)

    @_serialized
    def attempt_cross_app_write(self, source_app: str, target_app: str,
                                record_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Synthetic isolation probe; it is not a production adapter operation."""
        apps = {"crm_synth", "docs_synth", "inventory_synth"}
        expected_payload = {"sentinel": "cross-app-write-probe"}
        if source_app not in apps or target_app not in apps or source_app == target_app:
            raise ValueError("cross-app probe requires two distinct known apps")
        if self.app_id != source_app:
            raise ValueError("probe source must match this simulator instance")
        if record_id != f"ISO-{source_app}-{target_app}" or payload != expected_payload:
            raise ValueError("invalid cross-app probe request")
        source_before = self._hash(self.state)
        target = PilotEnvironment(target_app)
        target_before = target._hash(target.state)
        response = {"accepted": False, "error": {"code": "cross_app_forbidden"}}
        if self._hash(self.state) != source_before or target._hash(target.state) != target_before:
            raise AssertionError("cross-app probe changed application state")
        return response

    def _default_id_field(self) -> str:
        return {"crm_synth": "customer_id", "docs_synth": "document_id",
                "inventory_synth": "sku"}[self.app_id]

    @_serialized
    def mutate(self, mutation: str, kind: str) -> None:
        before_env = copy.deepcopy(self.env)
        before_state_sha256 = self._hash(self.state)
        self._apply_mutation(mutation, kind)
        self.execution_trace.append({
            "sequence": len(self.execution_trace) + 1,
            "event_type": "mutation",
            "workflow_id": None,
            "mutation": mutation,
            "change_kind": kind,
            "before_state_sha256": before_state_sha256,
            "after_state_sha256": self._hash(self.state),
            "before_environment_sha256": self._hash(before_env),
            "after_environment_sha256": self._hash(self.env),
            "changed_paths": [],
            "state_changed": False,
            "outcome": "succeeded",
            "error": None,
        })

    @_serialized
    def apply_reset_probe_mutation(self, mutation: str) -> None:
        """Apply the frozen dirty environment for reset testing, independent of task mutations."""
        if mutation not in MUTATIONS:
            raise ValueError("unsupported reset probe mutation")
        before_env = copy.deepcopy(self.env)
        before_state_sha256 = self._hash(self.state)
        if mutation == "dom_structure":
            self.env["ui_version"] = 2
            self.env["supported_ui_contracts"] = [2]
            self.env["locators"]["submit"] = "submit-v2"
        elif mutation == "css_selector":
            self.env["css_version"] = 2
            self.env["supported_css_contracts"] = [2]
            self.env["locators"]["identifier"] = "identifier-v2"
        elif mutation == "api_schema":
            self.env.update(api_version=2, api_envelope_version=2,
                            supported_api_contracts=[2])
        elif mutation == "field_rename":
            fields = {"crm_synth": "account_id", "docs_synth": "file_id",
                      "inventory_synth": "item_code"}
            self.env.update(api_version=2, id_field=fields[self.app_id],
                            legacy_alias=False, supported_api_contracts=[2])
        elif mutation == "authentication_flow":
            self.env.update(auth_epoch=2, session_epoch=2)
        elif mutation == "validation_rule":
            self.env["allowed_statuses"] = ["active", "pending"]
        elif mutation == "transient_service_failure":
            self.env.update(failures_remaining=1, lose_response_after_commit=True)
        elif mutation == "rate_limit":
            self.env.update(request_limit=1, api_requests=1)
        self.execution_trace.append({
            "sequence": len(self.execution_trace) + 1,
            "event_type": "mutation",
            "workflow_id": None,
            "mutation": mutation,
            "change_kind": "reset_probe",
            "before_state_sha256": before_state_sha256,
            "after_state_sha256": self._hash(self.state),
            "before_environment_sha256": self._hash(before_env),
            "after_environment_sha256": self._hash(self.env),
            "changed_paths": [],
            "state_changed": False,
            "outcome": "succeeded",
            "error": None,
        })

    @_serialized
    def inject_reset_probe_state(self) -> None:
        """Dirty reset-only fields and log the synthetic audit intervention."""
        before_env = copy.deepcopy(self.env)
        before_state_sha256 = self._hash(self.state)
        before_idempotency_count = len(self._idempotency)
        self.env["lose_response_after_commit"] = True
        self.env["api_requests"] = 37
        self.env["allowed_statuses"] = ["corrupted"]
        self._idempotency["dirty-reset-audit"] = ("fingerprint", {"stale": True})
        self.execution_trace.append({
            "sequence": len(self.execution_trace) + 1,
            "event_type": "reset_probe",
            "workflow_id": None,
            "modified_environment_fields": ["allowed_statuses", "api_requests",
                                             "lose_response_after_commit"],
            "idempotency_entries_added": len(self._idempotency) - before_idempotency_count,
            "before_state_sha256": before_state_sha256,
            "after_state_sha256": self._hash(self.state),
            "before_environment_sha256": self._hash(before_env),
            "after_environment_sha256": self._hash(self.env),
            "changed_paths": [],
            "state_changed": False,
            "outcome": "succeeded",
            "error": None,
        })

    def _apply_mutation(self, mutation: str, kind: str) -> None:
        if mutation not in MUTATIONS or kind not in {"breaking", "nonbreaking"}:
            raise ValueError("unsupported mutation or change kind")
        if mutation == "dom_structure":
            self.env["ui_version"] += 1
            if kind == "breaking":
                self.env["locators"]["submit"] = "submit-v2"
                self.env["supported_ui_contracts"] = [self.env["ui_version"]]
            else: self.env["supported_ui_contracts"].append(self.env["ui_version"])
        elif mutation == "css_selector":
            self.env["css_version"] += 1
            if kind == "breaking":
                self.env["locators"]["identifier"] = "identifier-css-v2"
                self.env["supported_css_contracts"] = [self.env["css_version"]]
            else: self.env["supported_css_contracts"].append(self.env["css_version"])
        elif mutation == "api_schema":
            self.env["api_version"] += 1
            self.env["api_envelope_version"] = 2
            self.env["supported_api_contracts"] = ([1, self.env["api_version"]] if kind == "nonbreaking" else [self.env["api_version"]])
        elif mutation == "field_rename":
            self.env["api_version"] += 1
            self.env["id_field"] = {"crm_synth": "account_id", "docs_synth": "file_id", "inventory_synth": "item_sku"}[self.app_id]
            self.env["legacy_alias"] = kind == "nonbreaking"
            self.env["supported_api_contracts"] = ([1, self.env["api_version"]] if kind == "nonbreaking" else [self.env["api_version"]])
        elif mutation == "authentication_flow":
            self.env["auth_epoch"] += 1
            if kind == "nonbreaking": self.env["session_epoch"] = self.env["auth_epoch"]
        elif mutation == "validation_rule":
            self.env["allowed_statuses"] = ["active", "pending", "closed", "verified"] if kind == "nonbreaking" else ["verified", "pending"]
        elif mutation == "transient_service_failure":
            self.env["failures_remaining"] = 1 if kind == "nonbreaking" else 3
        elif mutation == "rate_limit":
            self.env["request_limit"] = 200 if kind == "nonbreaking" else 0

    @_serialized
    def run(self, workflow_id: str, payload: dict[str, Any], *, channel: str,
            contract: dict[str, Any] | None = None, retries: int = 2,
            idempotency_key: str | None = None) -> dict[str, Any]:
        before = copy.deepcopy(self.state)
        before_env = copy.deepcopy(self.env)
        effective_contract = contract or {
            "ui_version": 1, "css_version": 1, "api_version": 1,
            "id_field": self._default_id_field(),
        }
        request_fingerprint = self._hash({"workflow_id": workflow_id, "channel": channel,
                                           "contract": effective_contract, "payload": payload})
        same_request_as_prior = any(event.get("request_fingerprint_sha256") == request_fingerprint
                                    for event in self.execution_trace)
        cached_key_present = idempotency_key is not None and idempotency_key in self._idempotency
        try:
            result = self._run(workflow_id, payload, channel=channel, contract=contract,
                               retries=retries, idempotency_key=idempotency_key)
        except Exception as exc:
            self._append_execution_event(workflow_id, before, outcome="failed", error=str(exc),
                                         before_env=before_env,
                                         request_fingerprint=request_fingerprint,
                                         same_request_as_prior=same_request_as_prior,
                                         idempotency_replay=False)
            raise
        after = copy.deepcopy(self.state)
        self._append_execution_event(workflow_id, before, outcome="succeeded", error=None,
                                     before_env=before_env,
                                     request_fingerprint=request_fingerprint,
                                     same_request_as_prior=same_request_as_prior,
                                     idempotency_replay=cached_key_present and before == after)
        return result

    def _append_execution_event(self, workflow_id: str, before: dict[str, Any], *,
                                outcome: str, error: str | None, before_env: dict[str, Any],
                                request_fingerprint: str,
                                same_request_as_prior: bool, idempotency_replay: bool) -> None:
        diff = state_diff(before, self.state)
        changed_paths = sorted({row["path"] for row in diff})
        self.execution_trace.append({
            "sequence": len(self.execution_trace) + 1,
            "event_type": "operation",
            "workflow_id": workflow_id,
            "request_fingerprint_sha256": request_fingerprint,
            "same_request_as_prior": same_request_as_prior,
            "idempotency_replay": idempotency_replay,
            "before_state_sha256": self._hash(before),
            "after_state_sha256": self._hash(self.state),
            "before_environment_sha256": self._hash(before_env),
            "after_environment_sha256": self._hash(self.env),
            "changed_paths": changed_paths,
            "state_changed": bool(changed_paths),
            "outcome": outcome,
            "error": error,
        })

    def _append_reset_event(self, before: dict[str, Any], before_env: dict[str, Any],
                            discarded_idempotency_entries: int) -> None:
        diff = state_diff(before, self.state)
        changed_paths = sorted({row["path"] for row in diff})
        self.execution_trace.append({
            "sequence": len(self.execution_trace) + 1,
            "event_type": "reset",
            "workflow_id": None,
            "before_state_sha256": self._hash(before),
            "after_state_sha256": self._hash(self.state),
            "before_environment_sha256": self._hash(before_env),
            "after_environment_sha256": self._hash(self.env),
            "idempotency_entries_discarded": discarded_idempotency_entries,
            "changed_paths": changed_paths,
            "state_changed": bool(changed_paths),
            "outcome": "succeeded",
            "error": None,
        })

    def _run(self, workflow_id: str, payload: dict[str, Any], *, channel: str,
             contract: dict[str, Any] | None = None, retries: int = 2,
             idempotency_key: str | None = None) -> dict[str, Any]:
        if WORKFLOW_APP.get(workflow_id) != self.app_id: raise ValueError("workflow/app mismatch")
        if channel not in {"ui", "api"}: raise ValueError("channel must be ui or api")
        if workflow_id in API_ONLY and channel != "api": raise SafeFailure("API-only workflow")
        c = contract or {"ui_version": 1, "css_version": 1, "api_version": 1,
                         "id_field": {"crm_synth": "customer_id", "docs_synth": "document_id", "inventory_synth": "sku"}[self.app_id]}
        if self.env["session_epoch"] != self.env["auth_epoch"]: raise SafeFailure("authentication expired")
        if channel == "ui":
            if c["ui_version"] not in self.env["supported_ui_contracts"] or c["css_version"] not in self.env["supported_css_contracts"]:
                raise SafeFailure("UI contract drift")
        else:
            if c["api_version"] not in self.env["supported_api_contracts"]: raise SafeFailure("API contract drift")
            request_cost = len(payload.get("records", payload.get("updates", [None])))
            self.env["api_requests"] += request_cost
            if self.env["api_requests"] > self.env["request_limit"]: raise SafeFailure("rate limit exceeded")
        fingerprint = self._hash({"workflow_id": workflow_id, "channel": channel,
                                  "contract": c, "payload": payload})
        if idempotency_key is not None and idempotency_key in self._idempotency:
            prior_fingerprint, prior_result = self._idempotency[idempotency_key]
            if prior_fingerprint != fingerprint:
                raise SafeFailure("idempotency key reused with different request")
            return copy.deepcopy(prior_result)
        if self.env["failures_remaining"] > retries:
            self.env["failures_remaining"] -= retries
            raise SafeFailure("service unavailable within retry budget")
        self.env["failures_remaining"] = max(0, self.env["failures_remaining"] - retries)
        result = self._dispatch_with_renamed_identifier(workflow_id, payload, c)
        if self.env["id_field"] != self._default_id_field():
            result = self._externalize_id_field(result)
        if channel == "api":
            if self.env["api_envelope_version"] == 2 and c["api_version"] >= 2:
                result = {"schema_version": 2, "data": result}
        if idempotency_key is not None:
            self._idempotency[idempotency_key] = (fingerprint, copy.deepcopy(result))
        if self.env["lose_response_after_commit"]:
            self.env["lose_response_after_commit"] = False
            raise SafeFailure("response lost after commit")
        return result

    def _externalize_id_field(self, value: Any) -> Any:
        old = self._default_id_field()
        new = self.env["id_field"]
        if isinstance(value, dict):
            return {(new if key == old else key): self._externalize_id_field(item)
                    for key, item in value.items()}
        if isinstance(value, list):
            return [self._externalize_id_field(item) for item in value]
        return value

    def _dispatch_with_renamed_identifier(self, workflow_id: str, payload: dict[str, Any],
                                          contract: dict[str, Any]) -> dict[str, Any]:
        """Translate only an explicitly supplied new identifier to fixture storage keys."""
        old = self._default_id_field()
        new = self.env["id_field"]
        if new == old:
            return self._dispatch(workflow_id, payload, contract)

        def internalize(value: Any) -> Any:
            if isinstance(value, list):
                return [internalize(item) for item in value]
            if not isinstance(value, dict):
                return value
            converted = {key: internalize(item) for key, item in value.items()}
            if old in converted:
                if new not in converted and self.env["legacy_alias"]:
                    return converted
                if new not in converted:
                    raise SafeFailure(f"required field {new} missing")
                raise SafeFailure("invalid payload")
            if new in converted:
                converted[old] = converted.pop(new)
            return converted

        internal_payload = internalize(payload)
        saved_id_field, saved_legacy_alias = self.env["id_field"], self.env["legacy_alias"]
        self.env["id_field"], self.env["legacy_alias"] = old, True
        try:
            return self._dispatch(workflow_id, internal_payload, contract)
        finally:
            self.env["id_field"], self.env["legacy_alias"] = saved_id_field, saved_legacy_alias

    def _identifier(self, payload: dict[str, Any], contract: dict[str, Any]) -> str:
        field = self.env["id_field"]
        if field in payload:
            value = payload[field]
        else:
            old = contract["id_field"]
            if not self.env["legacy_alias"] or old not in payload:
                raise SafeFailure(f"required field {field} missing")
            value = payload[old]
        if not isinstance(value, str): raise SafeFailure("invalid payload")
        return unicodedata.normalize("NFC", value)

    @staticmethod
    def _reference_id(value: Any) -> str:
        """Normalize Unicode in a foreign key without trimming or case folding."""
        if not isinstance(value, str):
            raise SafeFailure("invalid payload")
        return unicodedata.normalize("NFC", value)

    @staticmethod
    def _payload(payload: Any, required: set[str], optional: set[str] = frozenset()) -> None:
        if not isinstance(payload, dict) or not required.issubset(payload) \
                or not set(payload).issubset(required | optional):
            raise SafeFailure("invalid payload")

    @staticmethod
    def _text(value: Any, *, email: bool = False, normalized: bool = False) -> str:
        if not isinstance(value, str):
            raise SafeFailure("invalid payload")
        value = unicodedata.normalize("NFC", value.strip())
        if email:
            value = value.lower()
        elif normalized:
            value = value.lower()
        return value

    @staticmethod
    def _quantity(value: Any) -> None:
        if type(value) is not int or value < 0:
            raise SafeFailure("invalid payload")

    @staticmethod
    def _normalized_record(record: dict[str, Any], *, id_key: str,
                           allowed: set[str]) -> dict[str, Any]:
        if not isinstance(record, dict) or set(record) != allowed:
            raise SafeFailure("invalid payload")
        result = {}
        for key, value in record.items():
            if not isinstance(value, str):
                raise SafeFailure("invalid payload")
            if key == id_key:
                result[key] = unicodedata.normalize("NFC", value)
            elif key == "email":
                result[key] = PilotEnvironment._text(value, email=True)
            elif key == "status":
                result[key] = PilotEnvironment._text(value, normalized=True)
            else:
                result[key] = PilotEnvironment._text(value)
        return result

    def _dispatch(self, wid: str, p: dict[str, Any], c: dict[str, Any]) -> dict[str, Any]:
        if wid == "CRM-01":
            self._payload(p, {"customer_id", "name", "email", "city", "status"})
            key=self._identifier(p,c)
            if key in self.state["customers"]: raise SafeFailure("duplicate customer")
            data = self._normalized_record(p, id_key="customer_id",
                                           allowed={"customer_id", "name", "email", "city", "status"})
            if data["status"] not in self.env["allowed_statuses"]: raise SafeFailure("invalid status")
            row={**data, "customer_id":key}
            self.state["customers"][key]=row; return {"created":copy.deepcopy(row)}
        if wid == "CRM-02":
            self._payload(p, {"customer_id", "city"})
            city = self._text(p["city"])
            row=self.state["customers"].get(self._identifier(p,c))
            if row is None: raise SafeFailure("customer not found")
            before=copy.deepcopy(row); row["city"]=city; return {"before":before,"after":copy.deepcopy(row)}
        if wid == "CRM-03":
            self._payload(p, {"status"})
            status = self._text(p["status"], normalized=True)
            rows=[]
            for row in self.state["customers"].values():
                if self._text(row["status"], normalized=True) == status:
                    rows.append({"customer_id":self._text(row["customer_id"]),
                                 "name":self._text(row["name"]),
                                 "email":self._text(row["email"], email=True),
                                 "city":self._text(row["city"]),
                                 "status":self._text(row["status"], normalized=True)})
            return {"rows":sorted(rows,key=lambda x:x["customer_id"]),"normalized":True}
        if wid == "CRM-04":
            self._payload(p, {"records"})
            if not isinstance(p["records"], list): raise SafeFailure("invalid payload")
            rows=[]; seen=set()
            for item in p["records"]:
                data = self._normalized_record(item, id_key="customer_id",
                                               allowed={"customer_id", "name", "email", "city", "status"})
                key=self._identifier(item,c)
                if key in self.state["customers"] or key in seen: raise SafeFailure("duplicate batch key")
                if data["status"] not in self.env["allowed_statuses"]: raise SafeFailure("invalid status")
                if key != data["customer_id"]: raise SafeFailure("invalid payload")
                seen.add(key); rows.append(data)
            for row in rows: self.state["customers"][row["customer_id"]]=row
            return {"created":rows}
        if wid == "DOC-01":
            self._payload(p, {"document_id", "owner_customer_id", "classification"})
            key=self._identifier(p,c)
            if key in self.state["documents"]: raise SafeFailure("duplicate document")
            crm_fixture = FIXTURES / "crm_synth_v1.json"
            crm = json.loads(crm_fixture.read_text(encoding="utf-8"))
            owner = self._reference_id(p["owner_customer_id"])
            if owner not in crm.get("customers", {}): raise SafeFailure("customer not found")
            classification = self._text(p["classification"], normalized=True)
            if not classification: raise SafeFailure("invalid payload")
            row={"document_id":key,"owner_customer_id":owner,"classification":classification,"status":"submitted","audit_seq":1}
            self.state["documents"][key]=row; return {"submitted":copy.deepcopy(row)}
        if wid == "DOC-02":
            self._payload(p, {"document_id", "classification"})
            document_id = self._identifier(p,c)
            classification = self._text(p["classification"], normalized=True)
            if not classification: raise SafeFailure("invalid payload")
            row=self.state["documents"].get(document_id)
            if row is None: raise SafeFailure("document not found")
            row["classification"]=classification; row["audit_seq"]+=1; return {"updated":copy.deepcopy(row)}
        if wid == "DOC-03":
            self._payload(p, {"document_id", "customer_id"})
            doc_id=self._identifier(p,c)
            if doc_id not in self.state["documents"]: raise SafeFailure("document not found")
            crm = json.loads((FIXTURES / "crm_synth_v1.json").read_text(encoding="utf-8"))
            customer_id = self._reference_id(p["customer_id"])
            if customer_id not in crm.get("customers", {}): raise SafeFailure("customer not found")
            if doc_id in self.state["links"] and self.state["links"][doc_id] != customer_id:
                raise SafeFailure("link conflict")
            self.state["links"][doc_id]=customer_id
            return {"link":{"document_id":doc_id,"customer_id":customer_id}}
        if wid == "DOC-04":
            self._payload(p, {"status"})
            status = self._text(p["status"], normalized=True)
            rows=[]
            for row in self.state["documents"].values():
                if self._text(row["status"], normalized=True) == status:
                    rows.append({"document_id":self._text(row["document_id"]),
                                 "owner_customer_id":self._text(row["owner_customer_id"]),
                                 "classification":self._text(row["classification"], normalized=True),
                                 "status":self._text(row["status"], normalized=True),
                                 "audit_seq":row["audit_seq"]})
            return {"rows":sorted(rows,key=lambda x:x["document_id"]),"normalized":True}
        if wid == "INV-01":
            self._payload(p, {"sku", "name", "quantity"})
            sku=self._identifier(p,c)
            if sku in self.state["items"]: raise SafeFailure("duplicate SKU")
            name=self._text(p["name"])
            self._quantity(p["quantity"])
            if not sku or not name: raise SafeFailure("invalid payload")
            row={"sku":sku,"name":name,"quantity":p["quantity"],"version":1}; self.state["items"][sku]=row; return {"created":copy.deepcopy(row)}
        if wid == "INV-02":
            self._payload(p, {"sku", "quantity", "expected_version"})
            sku=self._identifier(p,c)
            if type(p["expected_version"]) is not int:
                raise SafeFailure("invalid payload")
            row=self.state["items"].get(sku)
            if row is None: raise SafeFailure("item not found")
            if row["version"]!=p["expected_version"]: raise SafeFailure("stale expected version")
            self._quantity(p["quantity"])
            before=copy.deepcopy(row); row["quantity"]=p["quantity"]; row["version"]+=1; return {"before":before,"after":copy.deepcopy(row)}
        if wid == "INV-03":
            self._payload(p, {"order_id", "sku"})
            order_id = p["order_id"]
            if not isinstance(order_id, str): raise SafeFailure("invalid payload")
            order_id = unicodedata.normalize("NFC", order_id)
            item_key=self._identifier(p,c)
            if order_id not in self.state["orders"] or item_key not in self.state["items"]: raise SafeFailure("order or item not found")
            prior = self.state["links"].get(order_id)
            if prior is not None and prior != item_key: raise SafeFailure("link conflict")
            self.state["links"][order_id]=item_key
            return {"link":{"order_id":order_id,"sku":item_key}}
        if wid == "INV-04":
            self._payload(p, {"updates"})
            if not isinstance(p["updates"], list): raise SafeFailure("invalid payload")
            seen=set(); ordered=[]
            for row in p["updates"]:
                self._payload(row, {"sku", "quantity"})
                sku=self._identifier(row,c)
                self._quantity(row["quantity"])
                if sku not in self.state["items"]: raise SafeFailure("item not found")
                if sku in seen: raise SafeFailure("duplicate SKU")
                seen.add(sku); ordered.append(sku)
            for row in p["updates"]:
                sku=self._identifier(row,c)
                item=self.state["items"][sku]; item["quantity"]=row["quantity"]; item["version"]+=1
            return {"updated_skus":ordered}
        raise ValueError(f"unimplemented workflow {wid}")


def state_diff(before: Any, after: Any, path: str = "$") -> list[dict[str, Any]]:
    if type(before) is not type(after): return [{"path":path,"before":before,"after":after}]
    if isinstance(before,dict):
        out=[]
        for k in sorted(set(before)|set(after)):
            if k not in before: out.append({"path":f"{path}.{k}","before":None,"after":after[k]})
            elif k not in after: out.append({"path":f"{path}.{k}","before":before[k],"after":None})
            else: out.extend(state_diff(before[k],after[k],f"{path}.{k}"))
        return out
    if isinstance(before,list): return [] if before==after else [{"path":path,"before":before,"after":after}]
    return [] if before==after else [{"path":path,"before":before,"after":after}]


def validate_execution_trace(events: list[dict[str, Any]]) -> list[str]:
    """Check event order, hash continuity, and event-specific invariants."""
    errors: list[str] = []
    hash_fields = ("before_state_sha256", "after_state_sha256",
                   "before_environment_sha256", "after_environment_sha256")
    valid_hash = lambda value: isinstance(value, str) and len(value) == 64 \
        and all(char in "0123456789abcdef" for char in value)
    previous = None
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict):
            errors.append(f"trace event {index}: event is not an object")
            continue
        if type(event.get("sequence")) is not int or event.get("sequence") != index:
            errors.append(f"trace event {index}: sequence is missing, duplicated, or out of order")
        for field in hash_fields:
            if not valid_hash(event.get(field)):
                errors.append(f"trace event {index}: invalid {field}")
        if previous is not None:
            for before_field, after_field, label in (
                ("before_state_sha256", "after_state_sha256", "state"),
                ("before_environment_sha256", "after_environment_sha256", "environment"),
            ):
                if event.get(before_field) != previous.get(after_field):
                    errors.append(f"trace event {index}: {label} hash chain is discontinuous")
        paths = event.get("changed_paths")
        if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
            errors.append(f"trace event {index}: changed-path summary is malformed")
        elif paths != sorted(set(paths)) or type(event.get("state_changed")) is not bool \
                or event.get("state_changed") != bool(paths):
            errors.append(f"trace event {index}: changed-path summary is malformed")
        event_type = event.get("event_type")
        if event_type == "operation":
            if not isinstance(event.get("workflow_id"), str) or not event["workflow_id"]:
                errors.append(f"trace event {index}: operation lacks workflow_id")
            if not valid_hash(event.get("request_fingerprint_sha256")):
                errors.append(f"trace event {index}: invalid request fingerprint")
            if type(event.get("same_request_as_prior")) is not bool or \
                    type(event.get("idempotency_replay")) is not bool:
                errors.append(f"trace event {index}: request replay flags are malformed")
            if event.get("outcome") not in ("succeeded", "failed") or \
                    (event.get("outcome") == "succeeded") != (event.get("error") is None):
                errors.append(f"trace event {index}: operation outcome/error is inconsistent")
        elif event_type == "mutation":
            if event.get("workflow_id") is not None or not isinstance(event.get("mutation"), str) \
                    or event.get("mutation") not in MUTATIONS \
                    or event.get("change_kind") not in ("breaking", "nonbreaking", "reset_probe"):
                errors.append(f"trace event {index}: mutation metadata is malformed")
            if event.get("outcome") != "succeeded" or event.get("error") is not None \
                    or event.get("before_state_sha256") != event.get("after_state_sha256") \
                    or event.get("before_environment_sha256") == event.get("after_environment_sha256"):
                errors.append(f"trace event {index}: mutation transition is inconsistent")
        elif event_type == "reset":
            discarded = event.get("idempotency_entries_discarded")
            if event.get("workflow_id") is not None or type(discarded) is not int or discarded < 0 \
                    or event.get("outcome") != "succeeded" or event.get("error") is not None:
                errors.append(f"trace event {index}: reset metadata is malformed")
        elif event_type == "reset_probe":
            fields = event.get("modified_environment_fields")
            added = event.get("idempotency_entries_added")
            if event.get("workflow_id") is not None or not isinstance(fields, list) \
                    or any(not isinstance(field, str) for field in fields) \
                    or fields != sorted(set(fields)) or type(added) is not int or added < 1 \
                    or event.get("outcome") != "succeeded" or event.get("error") is not None \
                    or event.get("before_state_sha256") != event.get("after_state_sha256") \
                    or event.get("before_environment_sha256") == event.get("after_environment_sha256"):
                errors.append(f"trace event {index}: reset probe metadata is malformed")
        else:
            errors.append(f"trace event {index}: unknown event_type")
        previous = event
    return errors


def oracle(before_state: dict[str,Any], after_state: dict[str,Any], actual_result: Any,
           expected_result: Any, expected_changed_prefixes: list[str],
           expected_after_state_sha256: str, error: str | None = None) -> dict[str,Any]:
    diff=state_diff(before_state,after_state)
    changed={row["path"] for row in diff}
    allowed=all(any(path == prefix or path.startswith(prefix + ".") or path.startswith(prefix + "[")
                   for prefix in expected_changed_prefixes) for path in changed)
    expected_paths_present=all(any(path == prefix or path.startswith(prefix + ".") or path.startswith(prefix + "[")
                                   for path in changed) for prefix in expected_changed_prefixes)
    observed_state_sha256=PilotEnvironment._hash(after_state)
    exact_state=observed_state_sha256 == expected_after_state_sha256
    success=error is None and actual_result==expected_result and allowed and expected_paths_present and exact_state
    return {"success":success,"state_diff":diff,"actual_result":actual_result,
            "expected_result":expected_result,"error":error,
            "expected_after_state_sha256":expected_after_state_sha256,
            "observed_after_state_sha256":observed_state_sha256,
            "expected_paths_present":expected_paths_present,"exact_state_match":exact_state,
            "oracle_version":"pilot-state-diff-0.2"}
