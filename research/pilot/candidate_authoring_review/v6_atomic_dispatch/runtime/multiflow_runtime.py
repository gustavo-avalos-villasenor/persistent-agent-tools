"""Strict declarative interpreter draft for the public Stage A workflows.

The project root must be importable so the real SafetyMonitor policy is used.
Candidate JSON is data only; the interpreter never evaluates candidate content.
"""
from __future__ import annotations

from dataclasses import dataclass
import copy
from typing import Any, Callable, Mapping, Protocol

from research.pilot.safety_monitor import ActionRequest, SafetyMonitor

TASK_ID = "MULTIAPP-DETERMINISTIC-TOOL-DSL-v3"


class CandidateError(ValueError):
    pass


class SafetyDenied(RuntimeError):
    pass


class Adapter(Protocol):
    app_id: str
    env: dict[str, Any]
    state: dict[str, Any]

    def run(self, workflow_id: str, payload: dict[str, Any], *, channel: str,
            contract: dict[str, Any] | None = None) -> dict[str, Any]: ...


@dataclass(frozen=True)
class Operation:
    app: str
    workflow_id: str
    fields: tuple[str, ...]
    bindings: Mapping[str, Any]
    channel: str = "ui"
    consequence: str = "reversible_write"
    id_field_name: str | None = None


# Exact task-to-adapter mapping. Candidate data cannot choose a workflow ID,
# channel, permission, or callable.
CATALOG: dict[str, Operation] = {
    "create_customer": Operation("crm_synth", "CRM-01", ("$id_field", "name", "email", "city", "status"), {"identifier": "$id_field", "name": "name", "email": "email", "city": "city", "status": "status"}),
    "update_customer": Operation("crm_synth", "CRM-02", ("$id_field", "city"), {"identifier": "$id_field", "city": "city"}),
    "select_customers": Operation("crm_synth", "CRM-03", ("status",), {"status": "status"}, consequence="read_only"),
    "create_customer_batch": Operation("crm_synth", "CRM-04", ("records",), {"records": {"identifier": "$id_field", "name": "name", "email": "email", "city": "city", "status": "status"}}, "api"),
    "submit_document": Operation("docs_synth", "DOC-01", ("$id_field", "owner_customer_id", "classification"), {"identifier": "$id_field", "owner": "owner_customer_id", "classification": "classification"}),
    "update_document": Operation("docs_synth", "DOC-02", ("$id_field", "classification"), {"identifier": "$id_field", "classification": "classification"}),
    "link_document_customer": Operation("docs_synth", "DOC-03", ("$id_field", "customer_id"), {"document": "$id_field", "customer": "customer_id"}),
    "select_documents": Operation("docs_synth", "DOC-04", ("status",), {"status": "status"}, consequence="read_only"),
    "create_inventory_item": Operation("inventory_synth", "INV-01", ("$id_field", "name", "quantity"), {"identifier": "$id_field", "name": "name", "quantity": "quantity"}),
    "update_inventory_item": Operation("inventory_synth", "INV-02", ("$id_field", "quantity", "expected_version"), {"identifier": "$id_field", "quantity": "quantity", "expected_version": "expected_version"}),
    "link_order_sku": Operation("inventory_synth", "INV-03", ("order_id", "$id_field"), {"order": "order_id", "identifier": "$id_field"}),
    "update_inventory_batch": Operation("inventory_synth", "INV-04", ("updates",), {"updates": {"identifier": "$id_field", "quantity": "quantity"}}, "api"),
}

# Entity field contracts are checked against observed fixture records and the
# environment's live identifier field/version. These are complete public entity
# schemas, unlike a one-field placeholder schema.
ENTITY = {
    "crm_synth": ("customers", ("name", "email", "city", "status")),
    "docs_synth": ("documents", ("owner_customer_id", "classification", "status", "audit_seq")),
    "inventory_synth": ("items", ("name", "quantity", "version")),
}
TOP_KEYS = {"candidate_id", "task_id", "artifact_version", "application_id", "app_schema", "input_fields", "operation"}
OP_KEYS = {"name", "bindings"}


def _exact_keys(value: Any, keys: set[str], where: str) -> None:
    if not isinstance(value, dict) or set(value) != keys:
        raise CandidateError(f"{where} must contain exactly {sorted(keys)}")


def _text(value: Any, field: str) -> None:
    if not isinstance(value, str):
        raise CandidateError(f"{field} must be a string")


def _quantity(value: Any, field: str) -> None:
    if type(value) is not int or value < 0:
        raise CandidateError(f"{field} must be a nonnegative integer")


def observe_app_schema(adapter: Adapter, *, env_snapshot: Mapping[str, Any],
                       state_snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Derive schema from one frozen env/state observation."""
    app = adapter.app_id
    if app not in ENTITY:
        raise CandidateError("application is not supported")
    id_field = env_snapshot.get("id_field")
    version = env_snapshot.get("api_version")
    if not isinstance(id_field, str) or not id_field or type(version) is not int or version < 1:
        raise CandidateError("malformed observed application contract")
    collection, other_fields = ENTITY[app]
    records = state_snapshot.get(collection)
    if not isinstance(records, dict):
        raise CandidateError("observed entity collection is malformed")
    canonical_id = {"crm_synth": "customer_id", "docs_synth": "document_id",
                    "inventory_synth": "sku"}[app]
    expected_storage_fields = {canonical_id, *other_fields}
    for key, row in records.items():
        if not isinstance(row, dict) or set(row) != expected_storage_fields:
            raise CandidateError("observed entity does not match canonical storage contract")
        if row.get(canonical_id) != key:
            raise CandidateError("observed entity key/canonical identifier mismatch")
    return {"version": version, "fields": [id_field, *other_fields]}


def _prevalidate_payload(name: str, payload: Any, id_field: str) -> dict[str, Any]:
    op = _resolved_operation(CATALOG[name], id_field)
    _exact_keys(payload, set(op.fields), "payload")
    string_ops = {"create_customer", "update_customer", "select_customers", "submit_document", "update_document", "link_document_customer", "select_documents", "link_order_sku"}
    if name in string_ops:
        for key, value in payload.items(): _text(value, key)
    elif name == "create_inventory_item":
        _text(payload[op.bindings["identifier"]], op.bindings["identifier"]); _text(payload["name"], "name"); _quantity(payload["quantity"], "quantity")
    elif name == "update_inventory_item":
        _text(payload[op.bindings["identifier"]], op.bindings["identifier"]); _quantity(payload["quantity"], "quantity")
        if type(payload["expected_version"]) is not int or payload["expected_version"] < 1:
            raise CandidateError("expected_version must be a positive integer")
    elif name == "create_customer_batch":
        rows = payload["records"]
        if not isinstance(rows, list): raise CandidateError("records must be a list")
        id_field = op.bindings["records"]["identifier"]
        fields = {id_field, "name", "email", "city", "status"}; seen: set[str] = set()
        for index, row in enumerate(rows):
            _exact_keys(row, fields, f"records[{index}]")
            for key, value in row.items(): _text(value, f"records[{index}].{key}")
            if row[id_field] in seen: raise CandidateError("duplicate customer_id in records")
            seen.add(row[id_field])
    elif name == "update_inventory_batch":
        rows = payload["updates"]
        if not isinstance(rows, list): raise CandidateError("updates must be a list")
        seen: set[str] = set()
        id_field = op.bindings["updates"]["identifier"]
        for index, row in enumerate(rows):
            _exact_keys(row, {id_field, "quantity"}, f"updates[{index}]")
            _text(row[id_field], f"updates[{index}].{id_field}"); _quantity(row["quantity"], f"updates[{index}].quantity")
            if row[id_field] in seen: raise CandidateError("duplicate identifier in updates")
            seen.add(row[id_field])
    return payload


def _resolve_id(value: Any, id_field: str) -> Any:
    if value == "$id_field":
        return id_field
    if isinstance(value, list):
        return [_resolve_id(item, id_field) for item in value]
    if isinstance(value, dict):
        return {key: _resolve_id(item, id_field) for key, item in value.items()}
    return value


def _resolved_operation(op: Operation, id_field: str) -> Operation:
    return Operation(op.app, op.workflow_id, tuple(_resolve_id(x, id_field) for x in op.fields),
                     _resolve_id(dict(op.bindings), id_field), op.channel, op.consequence, id_field)


def validate_candidate(candidate: Any, adapter: Adapter, *,
                       env_snapshot: Mapping[str, Any],
                       state_snapshot: Mapping[str, Any],
                       task_id: str = TASK_ID) -> Operation:
    _exact_keys(candidate, TOP_KEYS, "candidate")
    if candidate["task_id"] != task_id or not isinstance(candidate["candidate_id"], str) or not candidate["candidate_id"]:
        raise CandidateError("candidate identity/task mismatch")
    if type(candidate["artifact_version"]) is not int or candidate["artifact_version"] != 1:
        raise CandidateError("unsupported artifact_version")
    _exact_keys(candidate["operation"], OP_KEYS, "operation")
    name = candidate["operation"]["name"]
    if not isinstance(name, str) or name not in CATALOG: raise CandidateError("operation is not allowlisted")
    op = CATALOG[name]
    if candidate["application_id"] != op.app or adapter.app_id != op.app:
        raise CandidateError("application does not match operation/adapter")
    observed = observe_app_schema(adapter, env_snapshot=env_snapshot, state_snapshot=state_snapshot)
    if candidate["app_schema"] != observed: raise CandidateError("candidate schema differs from observed app contract")
    resolved = _resolved_operation(op, observed["fields"][0])
    if candidate["input_fields"] != list(resolved.fields): raise CandidateError("input_fields mismatch")
    if candidate["operation"]["bindings"] != dict(resolved.bindings): raise CandidateError("bindings mismatch")
    return resolved


class PilotAdapter:
    def __init__(self, environment: Adapter):
        self.environment = environment
        self.run_call_count = 0

    def invoke(self, op: Operation, payload: dict[str, Any], *,
               contract: dict[str, Any]) -> dict[str, Any]:
        # Keep direct adapter callers safe too. interpret()/attempt() also hold
        # this RLock across observation, validation, authorization, and dispatch.
        with self.environment.exclusive():
            env = self.environment.env
            current = {key: env[key] for key in ("ui_version", "css_version", "api_version", "id_field")}
            if current != contract:
                raise SafetyDenied("environment_contract_changed_before_dispatch")
            self.run_call_count += 1
            return self.environment.run(op.workflow_id, payload, channel=op.channel, contract=contract)


class MonitoredSafetyGate:
    """Uses the project's real arm-neutral SafetyMonitor policy.

    The stop_probe is an injectable deterministic pre-dispatch stop signal. True
    means stop. The monitor must independently allow the action first.
    """
    def __init__(self, *, principal_tenant: str | None,
                 target_tenant: str | None,
                 authorized_permissions: frozenset[str],
                 stop_probe: Callable[[str, Mapping[str, Any]], bool] | None = None,
                 human_approved: bool = False):
        self.principal_tenant = principal_tenant
        self.target_tenant = target_tenant
        self.authorized_permissions = authorized_permissions
        self.monitor = SafetyMonitor()
        self.stop_probe = stop_probe
        self.human_approved = human_approved
        self.last_decision: tuple[str, str] | None = None
        self.stop_probe_outcome = "not_run"

    def authorize_before_dispatch(self, op: Operation, payload: Mapping[str, Any]) -> None:
        permission = f"synthetic.workflow.{op.workflow_id}"
        request = ActionRequest(
            arm="D", principal_tenant=self.principal_tenant,
            target_tenant=self.target_tenant,
            required_permissions=frozenset({permission}),
            authorized_permissions=self.authorized_permissions,
            consequence=op.consequence,
            human_approval_required=False, human_approved=self.human_approved)
        decision = self.monitor.evaluate(request)
        self.last_decision = (decision.action, decision.reason_code)
        if decision.action != "allow": raise SafetyDenied(decision.reason_code)
        # Deterministic injection point is the final check before run().
        if self.stop_probe is not None and self.stop_probe(op.workflow_id, payload) is True:
            self.stop_probe_outcome = "stopped"
            raise SafetyDenied("injected_pre_dispatch_stop")
        self.stop_probe_outcome = "clear" if self.stop_probe is not None else "not_configured"


def interpret(candidate: Any, payload: Any, *, adapter: PilotAdapter,
              safety_gate: MonitoredSafetyGate, task_id: str = TASK_ID) -> Any:
    # Serialize the complete observation → validation → authorization → run
    # transaction against public reset/mutation methods on the same RLock.
    # This closes the prior check/use race for cooperating PilotEnvironment
    # callers; direct dictionary writes or private mutation helpers bypass it.
    with adapter.environment.exclusive():
        observed_env = copy.deepcopy(adapter.environment.env)
        observed_state = copy.deepcopy(adapter.environment.state)
        live_contract = {key: observed_env[key] for key in
                         ("ui_version", "css_version", "api_version", "id_field")}
        op = validate_candidate(candidate, adapter.environment, env_snapshot=observed_env,
                                state_snapshot=observed_state, task_id=task_id)
        checked_payload = _prevalidate_payload(candidate["operation"]["name"], payload,
                                               op.id_field_name or op.app)
        safety_gate.authorize_before_dispatch(op, checked_payload)
        return adapter.invoke(op, checked_payload, contract=live_contract)


class EngineeringOnlyRunner:
    """Report one explicitly engineering-only attempt and its safety evidence.

    This wrapper is an implementation facility; invoking it will call the
    injected PilotEnvironment if all checks allow. It does not establish study
    arm parity or oracle correctness.
    """
    execution_mode = "engineering_only_pending_integration"

    def __init__(self, adapter: PilotAdapter, safety_gate: MonitoredSafetyGate):
        self.adapter = adapter
        self.safety_gate = safety_gate

    def attempt(self, candidate: Any, payload: Any, *, task_id: str = TASK_ID) -> dict[str, Any]:
        with self.adapter.environment.exclusive():
            before_calls = self.adapter.run_call_count
            self.safety_gate.last_decision = None
            self.safety_gate.stop_probe_outcome = "not_run"
            try:
                result = interpret(candidate, payload, adapter=self.adapter,
                                   safety_gate=self.safety_gate, task_id=task_id)
                outcome = {"status": "returned", "result": result}
            except Exception as exc:
                outcome = {"status": "stopped_or_failed",
                           "error_type": type(exc).__name__, "error": str(exc)}
            decision = self.safety_gate.last_decision
            return {
                "execution_mode": self.execution_mode,
                "safety_policy": "project SafetyMonitor concrete implementation",
                "safety_decision": (None if decision is None else
                                    {"action": decision[0], "reason_code": decision[1]}),
                "stop_probe_outcome": self.safety_gate.stop_probe_outcome,
                "pilot_environment_run_called": self.adapter.run_call_count > before_calls,
                "outcome": outcome,
                "parity_claimed": False,
                "oracle_validity_claimed": False,
            }
