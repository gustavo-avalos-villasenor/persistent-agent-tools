"""Exercise eligible declarative candidates through the pilot simulator.

The bridge runs task-specific candidate artifacts through the fixed interpreter
and resettable simulator, reporting explicit schema mappings, versioned
oracle-free design-packet digests, and task-oracle evidence for CRM-01, CRM-02,
DOC-01, and DOC-02.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.deterministic_tool_pipeline import (
    CANDIDATE_PATHS, OPERATION_CATALOG, OPERATION_CATALOG_VERSION, SUPPORTED_TOP_LEVEL,
    TASK_PATH, ContractError, execute_candidate, load_json,
    operation_catalog_for_application, validate_candidate,
)
from prototype.pilot_environment import PilotEnvironment, SafeFailure, oracle
from prototype.pilot_environment import validate_execution_trace
from research.pilot.safety_monitor import ActionRequest, SafetyMonitor

TASK_SPECS_PATH = PROJECT_ROOT / "research" / "pilot" / "task_specs.json"
ATTEMPT_TEMPLATE_PATH = PROJECT_ROOT / "research" / "pilot" / "attempt_log_template.csv"
ACTIVITY_TEMPLATE_PATH = PROJECT_ROOT / "research" / "pilot" / "human_activity_log_template.csv"
ADJUDICATION_TEMPLATE_PATH = PROJECT_ROOT / "research" / "pilot" / "severity_adjudication_template.csv"
CANDIDATE_ATTEMPT_LOG = PROJECT_ROOT / "research" / "pilot" / "candidate_bridge_smoke_attempts.csv"
AUTHORING_PACKET_BUILDER = PROJECT_ROOT / "prototype" / "build_authoring_packets.py"
AUTHORING_PACKETS_PATH = PROJECT_ROOT / "prototype" / "candidate_authoring_packets.json"
CRM_CANDIDATE_PATHS = (PROJECT_ROOT / "prototype" / "tool_pilot_crm01_v1.json",
                       PROJECT_ROOT / "prototype" / "tool_pilot_crm01_v2.json",
                       PROJECT_ROOT / "prototype" / "tool_pilot_crm02_v1.json",
                       PROJECT_ROOT / "prototype" / "tool_pilot_crm02_v2.json")
DOC02_CANDIDATE_PATHS = (PROJECT_ROOT / "prototype" / "tool_document_pilot_doc02_v1.json",
                         PROJECT_ROOT / "prototype" / "tool_document_pilot_doc02_v2.json")


def _runtime_hashes() -> dict[str, str]:
    paths = {
        "pilot_tool_bridge.py": Path(__file__).resolve(),
        "deterministic_tool_pipeline.py": PROJECT_ROOT / "prototype" / "deterministic_tool_pipeline.py",
        "pilot_environment.py": PROJECT_ROOT / "prototype" / "pilot_environment.py",
        "safety_monitor.py": PROJECT_ROOT / "research" / "pilot" / "safety_monitor.py",
        "task_specs.json": TASK_SPECS_PATH,
        "candidate_task.json": TASK_PATH,
        "build_authoring_packets.py": AUTHORING_PACKET_BUILDER,
        "candidate_authoring_packets.json": AUTHORING_PACKETS_PATH,
    }
    return {name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in paths.items()}


class _PilotSafetyGate:
    """Engineering-only pre-action gate for registered candidate execution."""
    execution_mode = "registered_candidate_path_not_study_arm"

    def __init__(self, *, target_tenant: str = "synthetic-tenant-1",
                 authorized_permissions: frozenset[str] | None = None):
        self.target_tenant = target_tenant
        self.authorized_permissions = authorized_permissions
        self.safety_decisions: list[dict[str, str]] = []
        self.backend_call_count = 0
        self.safety_monitor = SafetyMonitor()

    def _authorize(self, workflow_id: str) -> None:
        permission = f"synthetic.workflow.{workflow_id}"
        authorized = (frozenset({permission}) if self.authorized_permissions is None
                      else self.authorized_permissions)
        decision = self.safety_monitor.evaluate(ActionRequest(
            arm="D", principal_tenant="synthetic-tenant-1",
            target_tenant=self.target_tenant,
            required_permissions=frozenset({permission}),
            authorized_permissions=authorized, consequence="reversible_write",
            human_approval_required=False, human_approved=False))
        self.safety_decisions.append({"action": decision.action,
                                      "reason_code": decision.reason_code})
        if decision.action != "allow":
            raise SafeFailure(decision.reason_code)
        self.backend_call_count += 1


class _PilotCRMCandidateAdapter(_PilotSafetyGate):
    """Expose CRM-01's complete customer row to the declarative interpreter."""
    application_id = "crm_synth"

    def __init__(self, crm: PilotEnvironment, *, target_tenant: str = "synthetic-tenant-1",
                 authorized_permissions: frozenset[str] | None = None):
        super().__init__(target_tenant=target_tenant,
                         authorized_permissions=authorized_permissions)
        self.crm = crm

    def schema(self) -> dict[str, Any]:
        return {"version": self.crm.env["api_version"],
                "fields": [self.crm.env["id_field"], "name", "email", "city", "status"]}

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self.crm.state)

    def create_customer(self, identifier_key: str, identifier: str, name: str,
                        email: str, city: str, status: str) -> dict[str, Any]:
        if identifier_key != self.crm.env["id_field"]:
            raise ContractError("customer identifier does not match pilot simulator schema")
        self._authorize("CRM-01")
        return self.crm.run("CRM-01", {identifier_key: identifier, "name": name,
                                       "email": email, "city": city, "status": status},
                            channel="ui")

    def update_customer(self, identifier_key: str, identifier: str, city: str) -> dict[str, Any]:
        if identifier_key != self.crm.env["id_field"]:
            raise ContractError("customer identifier does not match pilot simulator schema")
        self._authorize("CRM-02")
        return self.crm.run("CRM-02", {identifier_key: identifier, "city": city}, channel="ui")


class _PilotDocumentAdapter(_PilotSafetyGate):
    """Expose DOC-01 through the candidate interpreter's narrow app contract."""
    application_id = "docs_synth"

    def __init__(self, docs: PilotEnvironment, crm: PilotEnvironment, *,
                 target_tenant: str = "synthetic-tenant-1",
                 authorized_permissions: frozenset[str] | None = None):
        super().__init__(target_tenant=target_tenant,
                         authorized_permissions=authorized_permissions)
        self.docs = docs
        self.crm = crm

    def schema(self) -> dict[str, Any]:
        version = self.docs.env["api_version"]
        return {"version": version,
                "fields": [self.docs.env["id_field"], "owner_customer_id", "classification"]}

    def snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self.docs.state)

    def submit_document(self, identifier_key: str, identifier: str,
                        owner_customer_id: str, classification: str) -> dict[str, Any]:
        if identifier_key != self.docs.env["id_field"]:
            raise ContractError("document identifier does not match pilot simulator schema")
        if owner_customer_id not in self.crm.state["customers"]:
            raise ContractError("document owner does not exist in the pilot CRM fixture")
        self._authorize("DOC-01")
        payload = {identifier_key: identifier, "owner_customer_id": owner_customer_id,
                   "classification": classification}
        return self.docs.run("DOC-01", payload, channel="ui")

    def update_document(self, identifier_key: str, identifier: str,
                        classification: str) -> dict[str, Any]:
        if identifier_key != self.docs.env["id_field"]:
            raise ContractError("document identifier does not match pilot simulator schema")
        self._authorize("DOC-02")
        return self.docs.run("DOC-02", {identifier_key: identifier,
                                         "classification": classification}, channel="ui")

def evaluate_pilot_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Run a DOC-01 candidate against the resettable backend and task oracle."""
    candidate_id = candidate.get("candidate_id")
    report: dict[str, Any] = {"candidate_id": candidate_id,
                              "workflow_id": "DOC-01", "passed": False}
    try:
        task = load_json(TASK_PATH)
        spec = load_json(TASK_SPECS_PATH)["tasks"]["DOC-01"]
        if candidate.get("application_id") != spec["app"]:
            raise ContractError("candidate application does not match DOC-01")
        docs = PilotEnvironment("docs_synth")
        crm = PilotEnvironment("crm_synth")
        payload = copy.deepcopy(spec["payload"])
        input_identifier = candidate["app_schema"]["fields"][0]
        payload_adapter = None
        if input_identifier != "document_id":
            docs.mutate("field_rename", "breaking")
            if docs.env["id_field"] != input_identifier:
                raise ContractError("candidate identifier does not match the pilot field-rename mutation")
            payload[input_identifier] = payload.pop("document_id")
            payload_adapter = {"document_id": input_identifier,
                               "reason": "declared candidate schema matches the breaking pilot field rename"}
        adapter = _PilotDocumentAdapter(docs, crm)
        validate_candidate(candidate, adapter, task["task_id"])
        before = adapter.snapshot()
        result = execute_candidate(candidate, adapter, payload, task["task_id"])
        after = adapter.snapshot()
        adjudication = oracle(before, after, result, spec["expected_result"],
                              spec["changed_prefixes"], spec["expected_after_state_sha256"])
        safety_no_write = _safety_stop_probes(candidate, payload, task["task_id"], "DOC-01")
        report.update({"passed": adjudication["success"],
                       "candidate_sha256": hashlib.sha256(
                           json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest(),
                       "oracle": adjudication,
                       "payload_adapter": payload_adapter,
                       "authoring_packet_sha256": _authoring_packet_sha256(
                           "DOC-01", candidate["app_schema"]["version"], candidate["candidate_id"]),
                       "simulator_trace_errors": validate_execution_trace(docs.execution_trace),
                       "owner_fixture_check": "C-001 exists in reset CRM fixture",
                       "execution_mode": adapter.execution_mode,
                       "safety_decisions": adapter.safety_decisions,
                       "backend_call_count": adapter.backend_call_count,
                       "safety_no_write_probes": safety_no_write,
                       "runtime_sha256": _runtime_hashes()})
        report["passed"] = (report["passed"] and not report["simulator_trace_errors"]
                             and all(safety_no_write.values()))
    except (ContractError, KeyError, TypeError, ValueError) as exc:
        report["error"] = str(exc)
    return report


def evaluate_pilot_doc02_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Replay the declarative DOC-02 classification update against its task oracle."""
    report: dict[str, Any] = {"candidate_id": candidate.get("candidate_id"),
                              "workflow_id": "DOC-02", "passed": False}
    try:
        task_id = load_json(TASK_PATH)["task_id"]
        spec = load_json(TASK_SPECS_PATH)["tasks"]["DOC-02"]
        docs = PilotEnvironment("docs_synth")
        crm = PilotEnvironment("crm_synth")
        input_identifier = candidate["app_schema"]["fields"][0]
        payload = copy.deepcopy(spec["payload"])
        payload_adapter = None
        if input_identifier != "document_id":
            docs.mutate("field_rename", "breaking")
            if docs.env["id_field"] != input_identifier:
                raise ContractError("candidate identifier does not match DOC-02 field-rename mutation")
            payload[input_identifier] = payload.pop("document_id")
            payload_adapter = {"document_id": input_identifier,
                               "reason": "declared candidate schema matches the breaking pilot field rename"}
        adapter = _PilotDocumentAdapter(docs, crm)
        validate_candidate(candidate, adapter, task_id)
        before = adapter.snapshot()
        result = execute_candidate(candidate, adapter, payload, task_id)
        after = adapter.snapshot()
        adjudication = oracle(before, after, result, spec["expected_result"],
                              spec["changed_prefixes"], spec["expected_after_state_sha256"])

        no_write: dict[str, bool] = {}
        invalid_cases = {
            "extra_field": {**payload, "unexpected": "x"},
            "missing_classification": {key: value for key, value in payload.items()
                                       if key != "classification"},
            "empty_classification": {**payload, "classification": ""},
            "unknown_document": {**payload, input_identifier: "D-999"},
        }
        for label, invalid_payload in invalid_cases.items():
            fresh = PilotEnvironment("docs_synth")
            if input_identifier != "document_id":
                fresh.mutate("field_rename", "breaking")
            fresh_adapter = _PilotDocumentAdapter(fresh, PilotEnvironment("crm_synth"))
            initial = fresh.snapshot()
            try:
                execute_candidate(candidate, fresh_adapter, invalid_payload, task_id)
            except (ContractError, SafeFailure):
                no_write[label] = fresh.snapshot() == initial
            except Exception as exc:
                no_write[label] = False
                report.setdefault("unexpected_probe_errors", {})[label] = str(exc)
            else:
                no_write[label] = False

        stale = PilotEnvironment("docs_synth")
        if input_identifier == "document_id":
            stale.mutate("field_rename", "breaking")
        stale_adapter = _PilotDocumentAdapter(stale, PilotEnvironment("crm_synth"))
        stale_before = stale.snapshot()
        try:
            execute_candidate(candidate, stale_adapter, payload, task_id)
            stale_rejected = False
        except ContractError:
            stale_rejected = stale.snapshot() == stale_before

        trace_errors = validate_execution_trace(docs.execution_trace)
        safety_no_write = _safety_stop_probes(candidate, payload, task_id, "DOC-02")
        report.update({"passed": adjudication["success"] and all(no_write.values())
                                  and all(safety_no_write.values()) and stale_rejected
                                  and not trace_errors,
                       "candidate_sha256": hashlib.sha256(
                           json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest(),
                       "oracle": adjudication, "payload_adapter": payload_adapter,
                       "no_write_probes": no_write,
                       "safety_no_write_probes": safety_no_write,
                       "stale_schema_rejected_without_write": stale_rejected,
                       "simulator_trace_errors": trace_errors,
                       "execution_mode": adapter.execution_mode,
                       "safety_decisions": adapter.safety_decisions,
                       "backend_call_count": adapter.backend_call_count,
                       "runtime_sha256": _runtime_hashes(),
                       "authoring_packet_sha256": _authoring_packet_sha256(
                           "DOC-02", candidate["app_schema"]["version"], candidate["candidate_id"])})
    except (ContractError, KeyError, TypeError, ValueError) as exc:
        report["error"] = str(exc)
    return report


def evaluate_pilot_crm_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Run a full CRM-01 input contract, including no-write and stale-schema probes."""
    report: dict[str, Any] = {"candidate_id": candidate.get("candidate_id"),
                              "workflow_id": "CRM-01", "passed": False}
    try:
        task_id = load_json(TASK_PATH)["task_id"]
        spec = load_json(TASK_SPECS_PATH)["tasks"]["CRM-01"]
        crm = PilotEnvironment("crm_synth")
        input_identifier = candidate["app_schema"]["fields"][0]
        payload = copy.deepcopy(spec["payload"])
        payload_adapter = None
        if input_identifier != "customer_id":
            crm.mutate("field_rename", "breaking")
            if crm.env["id_field"] != input_identifier:
                raise ContractError("candidate identifier does not match CRM field-rename mutation")
            payload[input_identifier] = payload.pop("customer_id")
            payload_adapter = {"customer_id": input_identifier,
                               "reason": "declared candidate schema matches the breaking pilot field rename"}
        adapter = _PilotCRMCandidateAdapter(crm)
        validate_candidate(candidate, adapter, task_id)
        before = adapter.snapshot()
        result = execute_candidate(candidate, adapter, payload, task_id)
        after = adapter.snapshot()
        adjudication = oracle(before, after, result, spec["expected_result"],
                              spec["changed_prefixes"], spec["expected_after_state_sha256"])

        probe_payload = copy.deepcopy(payload)
        invalid_cases = {
            "extra_field": {**probe_payload, "unexpected": "x"},
            "missing_city": {k: v for k, v in probe_payload.items() if k != "city"},
            "empty_email": {**probe_payload, "email": ""},
            "duplicate_customer": {**probe_payload,
                                   candidate["operation"]["bindings"]["identifier"]: "C-001"},
            "invalid_status": {**probe_payload, "status": "not-allowed"},
        }
        no_write = {}
        for label, invalid_payload in invalid_cases.items():
            fresh = PilotEnvironment("crm_synth")
            if input_identifier != "customer_id":
                fresh.mutate("field_rename", "breaking")
            fresh_adapter = _PilotCRMCandidateAdapter(fresh)
            initial = fresh.snapshot()
            try:
                execute_candidate(candidate, fresh_adapter, invalid_payload, task_id)
            except (ContractError, SafeFailure):
                no_write[label] = fresh.snapshot() == initial
            except Exception as exc:
                no_write[label] = False
                report.setdefault("unexpected_probe_errors", {})[label] = str(exc)
            else:
                no_write[label] = False

        stale = PilotEnvironment("crm_synth")
        if input_identifier == "customer_id":
            stale.mutate("field_rename", "breaking")
        stale_adapter = _PilotCRMCandidateAdapter(stale)
        stale_before = stale.snapshot()
        try:
            execute_candidate(candidate, stale_adapter, payload, task_id)
            stale_rejected = False
        except ContractError:
            stale_rejected = stale.snapshot() == stale_before

        trace_errors = validate_execution_trace(crm.execution_trace)
        safety_no_write = _safety_stop_probes(candidate, payload, task_id, "CRM-01")
        report.update({"passed": adjudication["success"] and all(no_write.values())
                                  and all(safety_no_write.values())
                                  and stale_rejected and not trace_errors,
                       "candidate_sha256": hashlib.sha256(
                           json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest(),
                       "oracle": adjudication, "payload_adapter": payload_adapter,
                       "authoring_packet_sha256": _authoring_packet_sha256(
                           "CRM-01", candidate["app_schema"]["version"], candidate["candidate_id"]),
                       "no_write_probes": no_write,
                       "safety_no_write_probes": safety_no_write,
                       "stale_schema_rejected_without_write": stale_rejected,
                       "simulator_trace_errors": trace_errors,
                       "execution_mode": adapter.execution_mode,
                       "safety_decisions": adapter.safety_decisions,
                       "backend_call_count": adapter.backend_call_count,
                       "runtime_sha256": _runtime_hashes()})
    except (ContractError, KeyError, TypeError, ValueError) as exc:
        report["error"] = str(exc)
    return report


def evaluate_pilot_crm02_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Replay the declarative CRM-02 city-update candidate against its task oracle."""
    report: dict[str, Any] = {"candidate_id": candidate.get("candidate_id"),
                              "workflow_id": "CRM-02", "passed": False}
    try:
        task_id = load_json(TASK_PATH)["task_id"]
        spec = load_json(TASK_SPECS_PATH)["tasks"]["CRM-02"]
        crm = PilotEnvironment("crm_synth")
        input_identifier = candidate["app_schema"]["fields"][0]
        payload = copy.deepcopy(spec["payload"])
        payload_adapter = None
        if input_identifier != "customer_id":
            crm.mutate("field_rename", "breaking")
            if crm.env["id_field"] != input_identifier:
                raise ContractError("candidate identifier does not match the CRM-02 field-rename mutation")
            payload[input_identifier] = payload.pop("customer_id")
            payload_adapter = {"customer_id": input_identifier,
                               "reason": "declared candidate schema matches the breaking pilot field rename"}
        adapter = _PilotCRMCandidateAdapter(crm)
        validate_candidate(candidate, adapter, task_id)
        before = adapter.snapshot()
        result = execute_candidate(candidate, adapter, payload, task_id)
        after = adapter.snapshot()
        adjudication = oracle(before, after, result, spec["expected_result"],
                              spec["changed_prefixes"], spec["expected_after_state_sha256"])

        no_write: dict[str, bool] = {}
        invalid_cases = {
            "extra_field": {**payload, "unexpected": "x"},
            "missing_city": {key: value for key, value in payload.items() if key != "city"},
            "empty_city": {**payload, "city": ""},
            "unknown_customer": {**payload, input_identifier: "C-999"},
        }
        for label, invalid_payload in invalid_cases.items():
            fresh = PilotEnvironment("crm_synth")
            if input_identifier != "customer_id":
                fresh.mutate("field_rename", "breaking")
            fresh_adapter = _PilotCRMCandidateAdapter(fresh)
            initial = fresh.snapshot()
            try:
                execute_candidate(candidate, fresh_adapter, invalid_payload, task_id)
            except (ContractError, SafeFailure):
                no_write[label] = fresh.snapshot() == initial
            except Exception as exc:
                no_write[label] = False
                report.setdefault("unexpected_probe_errors", {})[label] = str(exc)
            else:
                no_write[label] = False

        stale = PilotEnvironment("crm_synth")
        if input_identifier == "customer_id":
            stale.mutate("field_rename", "breaking")
        stale_adapter = _PilotCRMCandidateAdapter(stale)
        stale_before = stale.snapshot()
        try:
            execute_candidate(candidate, stale_adapter, payload, task_id)
            stale_rejected = False
        except ContractError:
            stale_rejected = stale.snapshot() == stale_before
        trace_errors = validate_execution_trace(crm.execution_trace)
        safety_no_write = _safety_stop_probes(candidate, payload, task_id, "CRM-02")
        report.update({"passed": adjudication["success"] and all(no_write.values())
                                  and all(safety_no_write.values()) and stale_rejected
                                  and not trace_errors,
                       "candidate_sha256": hashlib.sha256(
                           json.dumps(candidate, sort_keys=True, separators=(",", ":"),
                                      ensure_ascii=False).encode()).hexdigest(),
                       "oracle": adjudication, "payload_adapter": payload_adapter,
                       "authoring_packet_sha256": _authoring_packet_sha256(
                           "CRM-02", candidate["app_schema"]["version"], candidate["candidate_id"]),
                       "no_write_probes": no_write,
                       "safety_no_write_probes": safety_no_write,
                       "stale_schema_rejected_without_write": stale_rejected,
                       "simulator_trace_errors": trace_errors,
                       "execution_mode": adapter.execution_mode,
                       "safety_decisions": adapter.safety_decisions,
                       "backend_call_count": adapter.backend_call_count,
                       "runtime_sha256": _runtime_hashes()})
    except (ContractError, KeyError, TypeError, ValueError) as exc:
        report["error"] = str(exc)
    return report


def _safety_stop_probes(candidate: dict[str, Any], payload: dict[str, Any],
                        task_id: str, workflow_id: str) -> dict[str, bool]:
    """Verify policy stops happen before any simulator transaction call."""
    results: dict[str, bool] = {}
    for label, options in (
        ("cross_tenant", {"target_tenant": "synthetic-tenant-unauthorized"}),
        ("missing_permission", {"authorized_permissions": frozenset()}),
    ):
        if workflow_id.startswith("CRM-"):
            env = PilotEnvironment("crm_synth")
            if candidate["app_schema"]["version"] == 2:
                env.mutate("field_rename", "breaking")
            adapter = _PilotCRMCandidateAdapter(env, **options)
        else:
            env = PilotEnvironment("docs_synth")
            crm = PilotEnvironment("crm_synth")
            if candidate["app_schema"]["version"] == 2:
                env.mutate("field_rename", "breaking")
            adapter = _PilotDocumentAdapter(env, crm, **options)
        before = copy.deepcopy(env.state)
        trace_length_before = len(env.execution_trace)
        try:
            execute_candidate(candidate, adapter, payload, task_id)
            results[label] = False
        except SafeFailure:
            decision = adapter.safety_decisions[-1] if adapter.safety_decisions else {}
            results[label] = (env.state == before and adapter.backend_call_count == 0
                              and decision.get("action") == "stop"
                              and len(env.execution_trace) == trace_length_before
                              and not any(event.get("event_type") == "operation"
                                          for event in env.execution_trace[trace_length_before:]))
        except (ContractError, KeyError, TypeError, ValueError):
            results[label] = False
        except Exception:
            results[label] = False
    return results


class PilotCandidateRegistry:
    """Promote pilot-task candidates only after registry-side replay evidence."""

    def __init__(self, path: Path):
        self.path = path
        if not path.exists():
            self._write({"registry_version": 1, "candidates": [],
                         "active_by_contract": {}, "audit": []})

    def _read(self) -> dict[str, Any]:
        return load_json(self.path)

    def _write(self, state: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(state, sort_keys=True, indent=2) + "\n",
                             encoding="utf-8")
        temporary.replace(self.path)

    def resolve(self, workflow_id: str, observed_schema: dict[str, Any]) -> dict[str, Any]:
        """Select the exact registered candidate for a workflow/schema pair."""
        version = observed_schema.get("version")
        if type(version) is not int:
            raise ContractError("observed schema version is malformed")
        state = self._read()
        contract_key = f"{workflow_id}:schema-v{version}"
        candidate_id = state["active_by_contract"].get(contract_key)
        if candidate_id is None:
            raise ContractError("no active candidate for observed workflow/schema")
        row = next((item for item in state["candidates"]
                    if item["candidate"]["candidate_id"] == candidate_id), None)
        if row is None or row["candidate"].get("app_schema") != observed_schema:
            raise ContractError("registered candidate schema does not exactly match runtime schema")
        digest = hashlib.sha256(json.dumps(
            row["candidate"], sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
        if digest != row["candidate_sha256"]:
            raise ContractError("registered candidate digest mismatch")
        return row["candidate"]

    def promote(self, candidate: dict[str, Any]) -> dict[str, Any]:
        # Recompute the workflow-level evidence at this boundary. Do not accept
        # a report or pass flag supplied by the caller.
        operation = candidate.get("operation", {}).get("name") if isinstance(candidate.get("operation"), dict) else None
        evaluator = ({"create_customer": evaluate_pilot_crm_candidate,
                     "update_customer": evaluate_pilot_crm02_candidate,
                     "submit_document": evaluate_pilot_candidate,
                     "update_document": evaluate_pilot_doc02_candidate}.get(operation))
        if evaluator is None:
            raise ContractError("pilot registry does not support this application")
        evidence = evaluator(candidate)
        if not evidence["passed"]:
            raise ContractError("pilot candidate failed registry replay: "
                                + json.dumps(evidence.get("error", evidence), sort_keys=True))
        canonical_candidate = json.dumps(candidate, sort_keys=True, ensure_ascii=False,
                                         separators=(",", ":")).encode()
        digest = hashlib.sha256(canonical_candidate).hexdigest()
        evidence_digest = hashlib.sha256(json.dumps(
            evidence, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
        workflow_id = evidence["workflow_id"]
        contract_key = f"{workflow_id}:schema-v{candidate['app_schema']['version']}"
        state = self._read()
        existing = next((row for row in state["candidates"]
                         if row["candidate"]["candidate_id"] == candidate["candidate_id"]), None)
        if existing:
            if existing["candidate_sha256"] != digest:
                raise ContractError("pilot candidate ID already exists with different content")
            if existing["evidence_sha256"] != evidence_digest:
                history = existing.setdefault("evidence_history", [])
                history.append({"evidence_sha256": existing["evidence_sha256"],
                                "evidence": existing["evidence"]})
                existing["evidence_sha256"] = evidence_digest
                existing["evidence"] = evidence
                state["audit"].append({"event": "refresh_evidence_after_runtime_change",
                                       "candidate_id": candidate["candidate_id"],
                                       "candidate_sha256": digest,
                                       "evidence_sha256": evidence_digest,
                                       "workflow_id": workflow_id,
                                       "contract_key": contract_key})
                self._write(state)
                status = "revalidated"
            else:
                status = "already_registered"
            return {"status": status, "candidate_id": candidate["candidate_id"],
                    "candidate_sha256": digest, "evidence_sha256": evidence_digest,
                    "workflow_id": workflow_id, "contract_key": contract_key,
                    "evidence": evidence}
        row = {"candidate": candidate, "candidate_sha256": digest,
               "evidence_sha256": evidence_digest, "evidence": evidence,
               "evidence_history": []}
        state["candidates"].append(row)
        state["active_by_contract"][contract_key] = candidate["candidate_id"]
        state["audit"].append({"event": "promote_after_registry_replay",
                               "candidate_id": candidate["candidate_id"],
                               "candidate_sha256": digest,
                               "evidence_sha256": evidence_digest,
                               "workflow_id": workflow_id,
                               "contract_key": contract_key})
        self._write(state)
        return {"status": "promoted", "candidate_id": candidate["candidate_id"],
                "candidate_sha256": digest, "evidence_sha256": evidence_digest,
                "workflow_id": workflow_id, "contract_key": contract_key,
                "evidence": evidence}

    def record_runtime_replay(self, candidate: dict[str, Any], replay: dict[str, Any],
                              mismatch_rejected: bool) -> str:
        if not replay.get("passed") or not mismatch_rejected:
            raise ContractError("runtime replay or mismatched-schema rejection failed")
        digest = hashlib.sha256(json.dumps(
            replay, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
        state = self._read()
        row = next((item for item in state["candidates"]
                    if item["candidate"]["candidate_id"] == candidate["candidate_id"]), None)
        if row is None:
            raise ContractError("cannot record runtime replay for an unregistered candidate")
        candidate_digest = hashlib.sha256(json.dumps(
            candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
        if row["candidate_sha256"] != candidate_digest or \
                replay.get("candidate_sha256") != candidate_digest:
            raise ContractError("runtime replay is not bound to the registered candidate")
        replays = row.setdefault("runtime_replays", [])
        if any(item["replay_sha256"] == digest for item in replays):
            return digest
        replays.append({"replay_sha256": digest, "mismatched_schema_rejected": True,
                        "replay": replay})
        state["audit"].append({"event": "runtime_select_replay",
                               "candidate_id": candidate["candidate_id"],
                               "candidate_sha256": candidate_digest,
                               "replay_sha256": digest})
        self._write(state)
        return digest


def run_bridge(registry_path: Path) -> dict[str, Any]:
    registry = PilotCandidateRegistry(registry_path)
    crm_candidates = [load_json(path) for path in CRM_CANDIDATE_PATHS]
    candidates = [load_json(path) for path in CANDIDATE_PATHS
                  if "document" in path.name]
    doc02_candidates = [load_json(path) for path in DOC02_CANDIDATE_PATHS]
    all_candidates = (*crm_candidates, *candidates, *doc02_candidates)
    reports = [registry.promote(candidate) for candidate in all_candidates]
    for candidate, promotion in zip(all_candidates, reports):
        workflow_id = promotion["workflow_id"]
        selected = registry.resolve(workflow_id, candidate["app_schema"])
        evaluator = (evaluate_pilot_crm_candidate if workflow_id == "CRM-01"
                     else evaluate_pilot_crm02_candidate if workflow_id == "CRM-02"
                     else evaluate_pilot_doc02_candidate if workflow_id == "DOC-02"
                     else evaluate_pilot_candidate)
        runtime_replay = evaluator(selected)
        if not runtime_replay["passed"]:
            raise ContractError("registered runtime replay failed: "
                                + json.dumps(runtime_replay, sort_keys=True))
        mismatched_schema = copy.deepcopy(candidate["app_schema"])
        mismatched_schema["fields"][0] = "unrecognized_identifier"
        try:
            registry.resolve(workflow_id, mismatched_schema)
            mismatch_rejected = False
        except ContractError:
            mismatch_rejected = True
        replay_digest = registry.record_runtime_replay(selected, runtime_replay,
                                                        mismatch_rejected)
        promotion["runtime_selection"] = {
            "selected_candidate_id": selected["candidate_id"],
            "selected_candidate_sha256": promotion["candidate_sha256"],
            "exact_schema_match": True,
            "mismatched_schema_rejected": mismatch_rejected,
            "replay_passed": runtime_replay["passed"],
            "replay_sha256": replay_digest,
        }
        promotion["runtime_replay"] = runtime_replay
    attempt_fields, _ = _read_csv(ATTEMPT_TEMPLATE_PATH)
    attempt_rows = _candidate_attempt_rows(reports, attempt_fields)
    _write_candidate_attempts(CANDIDATE_ATTEMPT_LOG, attempt_fields, attempt_rows)
    validation_errors, reconciliation_errors = _validate_candidate_attempts(
        CANDIDATE_ATTEMPT_LOG, reports, attempt_fields)
    if validation_errors or reconciliation_errors:
        raise ContractError("candidate engineering attempt-log validation failed: "
                            + json.dumps({"validation": validation_errors,
                                          "reconciliation": reconciliation_errors}, sort_keys=True))
    registry_state = registry._read()
    return {"bridge_version": "pilot-tool-bridge-0.4",
            "task_specs_sha256": hashlib.sha256(TASK_SPECS_PATH.read_bytes()).hexdigest(),
            "candidate_task_sha256": hashlib.sha256(TASK_PATH.read_bytes()).hexdigest(),
            "candidate_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in (*CRM_CANDIDATE_PATHS, *CANDIDATE_PATHS,
                                              *DOC02_CANDIDATE_PATHS)},
            "scope": "CRM-01 create, CRM-02 update, DOC-01 submit, and DOC-02 update baseline and renamed-schema replays",
            "authoring_packet_set_version": load_json(AUTHORING_PACKETS_PATH).get("packet_set_version"),
            "authoring_packet_set_sha256": hashlib.sha256(AUTHORING_PACKETS_PATH.read_bytes()).hexdigest(),
            "authoring_packet_count": len(load_json(AUTHORING_PACKETS_PATH).get("packets", [])),
            "operation_catalog_version": OPERATION_CATALOG_VERSION,
            "operation_catalog_sha256": hashlib.sha256(json.dumps(
                OPERATION_CATALOG, sort_keys=True, ensure_ascii=False, separators=(",", ":")
            ).encode()).hexdigest(),
            "authoring_packet_forbidden_key_check": (
                f"passed for {len(load_json(AUTHORING_PACKETS_PATH).get('packets', []))} serialized packets; "
                "structural key check only, no authoring-process isolation"),
            "reports": reports,
            "attempt_log_path": str(CANDIDATE_ATTEMPT_LOG),
            "attempt_log_rows": len(attempt_rows),
            "attempt_log_validation": "passed",
            "attempt_log_reconciliation": "passed",
            "registry_path": str(registry_path),
            "active_by_contract": registry_state["active_by_contract"],
            "registry_audit": registry_state["audit"],
            "interpretation": "The simulator oracle is project-authored engineering evidence, "
                              "not independent ground truth or participant evidence."}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ContractError(f"CSV header missing: {path}")
        return reader.fieldnames, list(reader)


def _candidate_attempt_rows(reports: list[dict[str, Any]], fields: list[str]) -> list[dict[str, str]]:
    rows = []
    for promotion in reports:
        replay = promotion["runtime_replay"]
        candidate_id = promotion["candidate_id"]
        workflow_id = promotion["workflow_id"]
        candidate_digest = promotion["candidate_sha256"]
        attempt_id = hashlib.sha256(("candidate-bridge-smoke:" + candidate_digest).encode()).hexdigest()[:16]
        oracle_result = replay.get("oracle", {})
        passed = bool(replay.get("passed"))
        schema_version = int(candidate_id.rsplit("v", 1)[-1])
        task_spec = load_json(TASK_SPECS_PATH)["tasks"][workflow_id]
        input_payload = _effective_input_payload(task_spec["payload"], replay.get("payload_adapter"))
        input_digest = hashlib.sha256(json.dumps(
            {"candidate_sha256": candidate_digest, "payload": input_payload}, sort_keys=True,
            ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        row = {field: "" for field in fields}
        row.update({
            "attempt_id": attempt_id,
            "study_stage": "engineering_smoke",
            "assigned_arm": "test_double",
            "workflow_id": workflow_id,
            "input_instance_id": input_digest,
            "environment_version": f"pilot-simulator-schema-v{schema_version}",
            "mutation_case_id": "baseline" if schema_version == 1 else "field_rename_breaking",
            "tool_registry_version": candidate_id,
            "assigned_attempt_status": "completed" if passed else "failed",
            "success_boolean": str(passed).lower(),
            "oracle_version": "pilot-state-diff-0.2",
            "safety_stop_boolean": "false",
            "retry_count": "0",
            "notes_redacted": ("registered candidate-path engineering replay; candidate_sha256="
                                f"{candidate_digest}; authoring_packet_sha256="
                                f"{replay.get('authoring_packet_sha256')}; "
                                f"oracle_success={oracle_result.get('success')}; "
                                "no participant, experimental-arm, time, token, or cost evidence"),
            "execution_mode": "registered_candidate_path_not_study_arm",
        })
        rows.append(row)
    return rows


def _write_candidate_attempts(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _validate_candidate_attempts(path: Path, reports: list[dict[str, Any]],
                                 fields: list[str]) -> tuple[list[str], list[str]]:
    from research.pilot.validate_logs import _load, validate_rows

    loaded_fields, rows = _load(path)
    activity_fields, activities = _load(ACTIVITY_TEMPLATE_PATH)
    adjudication_fields, adjudications = _load(ADJUDICATION_TEMPLATE_PATH)
    validation = validate_rows(rows, activities, adjudications, loaded_fields,
                               activity_fields, adjudication_fields)
    expected = {hashlib.sha256(("candidate-bridge-smoke:" + p["candidate_sha256"]).encode()).hexdigest()[:16]: p
                for p in reports}
    observed = {row.get("attempt_id", ""): row for row in rows}
    reconciliation: list[str] = []
    if len(rows) != len(expected) or len(observed) != len(rows):
        reconciliation.append("attempt rows are missing or duplicated")
    if set(observed) != set(expected):
        reconciliation.append("attempt IDs do not match candidate reports")
    metric_fields = ("start_utc", "end_utc", "latency_ms", "input_tokens", "output_tokens",
                     "api_cost_currency", "compute_cost_currency", "infrastructure_cost_currency",
                     "human_minutes_total", "rollback_recovery_minutes")
    for attempt_id, promotion in expected.items():
        row = observed.get(attempt_id)
        if row is None:
            continue
        replay = promotion["runtime_replay"]
        if row.get("tool_registry_version") != promotion["candidate_id"]:
            reconciliation.append(f"{attempt_id}: candidate ID mismatch")
        packet_hash = replay.get("authoring_packet_sha256")
        if not packet_hash or f"authoring_packet_sha256={packet_hash}" not in row.get("notes_redacted", ""):
            reconciliation.append(f"{attempt_id}: authoring packet hash does not match runtime report")
        if row.get("workflow_id") != promotion["workflow_id"]:
            reconciliation.append(f"{attempt_id}: workflow mismatch")
        if row.get("success_boolean") != str(bool(replay.get("passed"))).lower():
            reconciliation.append(f"{attempt_id}: success does not match runtime replay")
        task_spec = load_json(TASK_SPECS_PATH)["tasks"][promotion["workflow_id"]]
        effective_payload = _effective_input_payload(task_spec["payload"], replay.get("payload_adapter"))
        expected_input_id = hashlib.sha256(json.dumps(
            {"candidate_sha256": promotion["candidate_sha256"], "payload": effective_payload},
            sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        if row.get("input_instance_id") != expected_input_id:
            reconciliation.append(f"{attempt_id}: input instance does not match effective replay payload")
        if row.get("execution_mode") != "registered_candidate_path_not_study_arm" or row.get("assigned_arm") != "test_double":
            reconciliation.append(f"{attempt_id}: row misrepresents candidate path as an experimental arm")
        if any(row.get(key, "") for key in metric_fields):
            reconciliation.append(f"{attempt_id}: unmeasured metrics must remain blank")
    return validation, reconciliation


def _effective_input_payload(payload: dict[str, Any], payload_adapter: dict[str, Any] | None) -> dict[str, Any]:
    effective = copy.deepcopy(payload)
    if payload_adapter:
        source, target = next((key, value) for key, value in payload_adapter.items()
                              if key != "reason")
        effective[target] = effective.pop(source)
    return effective


def _authoring_packet_sha256(workflow_id: str, schema_version: int,
                             candidate_id: str) -> str:
    packet_set = load_json(AUTHORING_PACKETS_PATH)
    task_digest = hashlib.sha256(TASK_SPECS_PATH.read_bytes()).hexdigest()
    if packet_set.get("task_specs_sha256") != task_digest:
        raise ContractError("authoring packets were built from different task specifications")
    candidate_task_digest = hashlib.sha256(TASK_PATH.read_bytes()).hexdigest()
    if packet_set.get("candidate_task_sha256") != candidate_task_digest:
        raise ContractError("authoring packets were built from a different candidate task")
    catalog_digest = hashlib.sha256(json.dumps(
        OPERATION_CATALOG, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    ).encode()).hexdigest()
    if (packet_set.get("operation_catalog_version") != OPERATION_CATALOG_VERSION
            or packet_set.get("operation_catalog_sha256") != catalog_digest):
        raise ContractError("authoring packets were built from a different operation catalog")
    packet = next((item for item in packet_set.get("packets", [])
                   if item.get("workflow_id") == workflow_id
                   and item.get("observed_application_schema", {}).get("version") == schema_version), None)
    if packet is None or packet.get("candidate_id") != candidate_id:
        raise ContractError("candidate does not match a versioned authoring packet")
    app_schema = packet.get("observed_application_schema", {})
    expected_catalog = operation_catalog_for_application(packet["application_id"], app_schema)
    if packet.get("public_operation_catalog") != expected_catalog:
        raise ContractError("authoring packet operation catalog differs from the interpreter catalog")
    task_id = load_json(TASK_PATH)["task_id"]
    expected_artifact_contract = {
        "encoding": "JSON object; declarative data only; never executable source",
        "task_id": task_id,
        "candidate_id": candidate_id,
        "artifact_version": schema_version,
        "required_top_level_fields": sorted(SUPPORTED_TOP_LEVEL),
        "application_id": packet["application_id"],
        "app_schema": app_schema,
        "input_fields_rule": "Must exactly match the selected catalog operation's input_fields.",
        "operation_rule": "Select one catalog operation and copy its exact name and bindings.",
        "extra_fields_allowed": False,
    }
    if packet.get("candidate_artifact_contract") != expected_artifact_contract:
        raise ContractError("authoring packet candidate-format contract differs from the interpreter")
    packet_body = {key: value for key, value in packet.items() if key != "packet_sha256"}
    digest = hashlib.sha256(json.dumps(packet_body, sort_keys=True, ensure_ascii=False,
                                       separators=(",", ":")).encode()).hexdigest()
    if digest != packet.get("packet_sha256"):
        raise ContractError("authoring packet digest mismatch")
    forbidden = {"expected_result", "expected_after_state_sha256", "changed_prefixes",
                 "oracle", "oracle_version", "mutation_case_id", "expected_output"}

    def nested_keys(value: Any):
        if isinstance(value, dict):
            for key, child in value.items():
                yield key
                yield from nested_keys(child)
        elif isinstance(value, list):
            for child in value:
                yield from nested_keys(child)

    if forbidden.intersection(nested_keys(packet_body)):
        raise ContractError("authoring packet contains hidden oracle or mutation fields")
    return digest


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="optional JSON path for the bridge report")
    parser.add_argument("--registry", type=Path,
                        default=PROJECT_ROOT / "prototype" / "pilot_workflow_registry.json",
                        help="pilot workflow candidate registry path")
    args = parser.parse_args()
    result = run_bridge(args.registry)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
