"""Tiny local lifecycle simulator; specifications are supplied by a human."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Any

METHOD_VERSION = "adapt-synthetic-method-1.1"
ENVIRONMENT_VERSION = "fake-web-workflow-v1-to-v2-schema-mutation"


class ContractError(RuntimeError):
    pass


class FakeWebApp:
    def __init__(self, schema_version: int = 1):
        self.application_id = "crm_synth"
        self.schema_version = schema_version
        self.records: dict[str, dict[str, str]] = {}

    def schema(self) -> dict[str, Any]:
        identifier = "customer_id" if self.schema_version == 1 else "account_id"
        return {"version": self.schema_version, "fields": [identifier, "status"]}

    def create_record(self, identifier_key: str, identifier: str, status: str) -> dict[str, str]:
        if identifier_key != self.schema()["fields"][0]:
            raise ValueError("identifier field does not match current schema")
        if not identifier or not status:
            raise ValueError(f"{identifier_key} and status are required")
        if identifier in self.records:
            raise ValueError(f"duplicate {identifier_key}")
        self.records[identifier] = {identifier_key: identifier, "status": status}
        return dict(self.records[identifier])

    def snapshot(self) -> dict[str, dict[str, str]]:
        return json.loads(json.dumps(self.records))

    def restore(self, state: dict[str, dict[str, str]]) -> None:
        self.records = json.loads(json.dumps(state))


class Registry:
    def __init__(self, path: Path):
        self.path = path
        if not path.exists():
            self._save({"registry_version": 1, "active": None, "versions": [], "audit": []})

    def _load(self) -> dict[str, Any]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def register(self, spec: dict[str, Any], event: str = "register",
                 app: FakeWebApp | None = None) -> None:
        if app is not None:
            validate_spec(spec, app)
        state = self._load()
        version = len(state["versions"]) + 1
        artifact = dict(spec, version=version, method_version=METHOD_VERSION)
        state["versions"].append(artifact)
        state["active"] = version
        state["audit"].append({"event": event, "version": version, "method_version": METHOD_VERSION})
        self._save(state)

    def active(self) -> dict[str, Any]:
        state = self._load()
        if state["active"] is None:
            raise ContractError("registry has no active tool")
        return state["versions"][state["active"] - 1]

    def rollback(self) -> int:
        state = self._load()
        current = state["active"]
        if current is None or current < 2:
            raise ContractError("no prior registered version to roll back to")
        state["active"] = current - 1
        state["audit"].append({"event": "rollback", "from": current, "to": current - 1,
                               "method_version": METHOD_VERSION})
        self._save(state)
        return current - 1


def validate_spec(spec: dict[str, Any], app: FakeWebApp) -> None:
    actual = app.schema()
    if spec["expected_schema_version"] != actual["version"] or spec["required_fields"] != actual["fields"]:
        raise ContractError("schema drift: tool contract does not match application; no action executed")
    implementation_id = spec.get("implementation_id")
    if implementation_id is not None:
        from prototype.agent_generated_tools import GENERATED_IMPLEMENTATIONS
        if implementation_id not in GENERATED_IMPLEMENTATIONS:
            raise ContractError(f"unknown registered implementation: {implementation_id}")


def execute(registry: Registry, app: FakeWebApp, payload: dict[str, str]) -> dict[str, str]:
    spec = registry.active()
    validate_spec(spec, app)
    if set(payload) != set(spec["required_fields"]):
        raise ContractError("payload keys do not match the registered contract")
    implementation_id = spec.get("implementation_id")
    if implementation_id is not None:
        from prototype.agent_generated_tools import GENERATED_IMPLEMENTATIONS
        implementation = GENERATED_IMPLEMENTATIONS.get(implementation_id)
        if implementation is None:
            raise ContractError(f"unknown registered implementation: {implementation_id}")
        return implementation(app, payload)
    identifier_key = spec["required_fields"][0]
    return app.create_record(identifier_key, payload[identifier_key], payload["status"])


def supplied_spec(app: FakeWebApp) -> dict[str, Any]:
    """Manually supplied builder input, not LLM output."""
    schema = app.schema()
    return {"tool_name": "create_customer_record", "expected_schema_version": schema["version"],
            "required_fields": schema["fields"], "builder": "manually supplied specification"}


def agent_generated_spec(app: FakeWebApp) -> dict[str, Any]:
    """Register the assistant-authored reference implementation for this schema."""
    schema = app.schema()
    implementation_id = {1: "codex_create_customer_v1", 2: "codex_create_customer_v2"}.get(schema["version"])
    if implementation_id is None:
        raise ContractError(f"no agent-authored tool artifact for schema version {schema['version']}")
    return {"tool_name": "create_customer_record", "expected_schema_version": schema["version"],
            "required_fields": schema["fields"], "implementation_id": implementation_id,
            "builder": "Codex-authored deterministic reference artifact"}


def run_agent_generated_demo(registry_path: Path) -> dict[str, Any]:
    """Execute the assistant-authored artifact on post-authoring synthetic payloads."""
    app = FakeWebApp(schema_version=1)
    registry = Registry(registry_path)
    registry.register(agent_generated_spec(app), event="agent_generated_v1_register", app=app)
    first_payload = {"customer_id": "HELDOUT-C-101", "status": "pending"}
    second_payload = {"customer_id": "HELDOUT-C-202", "status": "active"}
    first = execute(registry, app, first_payload)
    second = execute(registry, app, second_payload)
    state_before_invalid_payload = app.snapshot()
    try:
        execute(registry, app, {**first_payload, "unexpected": "field"})
        invalid_payload_result = "unexpected success"
    except ContractError as exc:
        invalid_payload_result = str(exc)
    invalid_payload_had_no_side_effect = app.snapshot() == state_before_invalid_payload

    state_before_drift = app.snapshot()
    app.schema_version = 2
    try:
        execute(registry, app, {"customer_id": "HELDOUT-C-303", "status": "open"})
        stale_tool_result = "unexpected success"
    except ContractError as exc:
        stale_tool_result = str(exc)
    drift_had_no_side_effect = app.snapshot() == state_before_drift

    registry.register(agent_generated_spec(app), event="agent_generated_v2_register", app=app)
    third = execute(registry, app, {"account_id": "HELDOUT-C-303", "status": "closed"})
    source = Path(__file__).with_name("agent_generated_tools.py")
    task = Path(__file__).with_name("agent_generated_task.json")
    return {
        "run_id": "agent-authored-crm-create-smoke-v1",
        "builder": "Codex authored the deterministic wrapper from the task brief and observed schema; no API-based or autonomous synthesis was used",
        "tool_artifact_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "task_brief_sha256": hashlib.sha256(task.read_bytes()).hexdigest(),
        "post_authoring_synthetic_inputs": [first_payload, second_payload,
                                       {"account_id": "HELDOUT-C-303", "status": "closed"}],
        "v1_results": [first, second],
        "invalid_payload_result": invalid_payload_result,
        "invalid_payload_had_no_side_effect": invalid_payload_had_no_side_effect,
        "stale_v1_result_after_schema_change": stale_tool_result,
        "schema_drift_had_no_side_effect": drift_had_no_side_effect,
        "v2_result_after_controlled_update": third,
        "final_state": app.snapshot(),
        "registry_audit": Registry(registry_path)._load()["audit"],
        "interpretation": "single synthetic reference case; not an autonomous synthesis or comparative study result",
    }


def run_demo(registry_path: Path) -> dict[str, Any]:
    app = FakeWebApp()
    registry = Registry(registry_path)
    registry.register(supplied_spec(app), app=app)
    first = execute(registry, app, {"customer_id": "SYN-001", "status": "open"})
    pre_drift = app.snapshot()
    app.schema_version = 2
    try:
        execute(registry, app, {"customer_id": "SYN-002", "status": "open"})
        drift_result = "unexpected success"
    except ContractError as exc:
        drift_result = str(exc)
    no_side_effect = app.snapshot() == pre_drift
    repaired_spec = supplied_spec(app)
    registry.register(repaired_spec, event="controlled_update", app=app)
    second = execute(registry, app, {"account_id": "SYN-002", "status": "open"})
    active_after_update = registry.active()["version"]
    rollback_to = registry.rollback()
    state_before_stale_call = app.snapshot()
    try:
        execute(registry, app, {"customer_id": "SYN-003", "status": "open"})
        stale_rollback_result = "unexpected success"
    except ContractError as exc:
        stale_rollback_result = str(exc)
    rollback_did_not_undo_app_state = app.snapshot() == state_before_stale_call
    return {"method_version": METHOD_VERSION, "environment_version": ENVIRONMENT_VERSION,
            "builder": "manually supplied specification (no AI generation)", "first_result": first,
            "drift_result": drift_result, "drift_had_no_side_effect": no_side_effect,
            "updated_result": second, "active_after_update": active_after_update,
            "rollback_active_version": rollback_to,
            "stale_tool_after_registry_rollback": stale_rollback_result,
            "registry_rollback_did_not_undo_application_state": rollback_did_not_undo_app_state,
            "audit": Registry(registry_path)._load()["audit"]}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=Path("prototype/data/registry.json"))
    parser.add_argument("--agent-generated-demo", action="store_true",
                        help="run the assistant-authored post-authoring synthetic CRM reference case")
    args = parser.parse_args()
    runner = run_agent_generated_demo if args.agent_generated_demo else run_demo
    print(json.dumps(runner(args.registry), indent=2, sort_keys=True))
