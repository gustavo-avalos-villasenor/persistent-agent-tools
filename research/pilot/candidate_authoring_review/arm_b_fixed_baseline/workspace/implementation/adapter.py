"""Fixed deterministic arm-B adapter for the supplied local PilotEnvironment."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

VERSION = "fixed-b-1.0"
ROOT = Path(__file__).resolve().parents[1]
PACKETS = ROOT.parent / "public_inputs" / "B_task_packets.jsonl"
SIMULATOR = ROOT.parent / "public_inputs" / "prototype" / "pilot_environment.py"

# Input and nested batch row shapes are fixed by the packet workflow.
SPECS = {
    "CRM-01": ("crm_synth", "ui", {"customer_id", "name", "email", "city", "status"}),
    "CRM-02": ("crm_synth", "ui", {"customer_id", "city"}),
    "CRM-03": ("crm_synth", "ui", {"status"}),
    "CRM-04": ("crm_synth", "api", {"records"}),
    "DOC-01": ("docs_synth", "ui", {"document_id", "owner_customer_id", "classification"}),
    "DOC-02": ("docs_synth", "ui", {"document_id", "classification"}),
    "DOC-03": ("docs_synth", "ui", {"document_id", "customer_id"}),
    "DOC-04": ("docs_synth", "ui", {"status"}),
    "INV-01": ("inventory_synth", "ui", {"sku", "name", "quantity"}),
    "INV-02": ("inventory_synth", "ui", {"sku", "quantity", "expected_version"}),
    "INV-03": ("inventory_synth", "ui", {"order_id", "sku"}),
    "INV-04": ("inventory_synth", "api", {"updates"}),
}
CONTEXT_FIELDS = {"application_id", "application_version", "baseline_api_observations",
                  "baseline_fixture", "baseline_ui_observations", "channel",
                  "input_payload", "public_documents", "task_goal", "workflow_id"}
BUDGET_FIELDS = {"compute_budget", "exploration_budget", "inference_settings",
                 "model_family_version", "network_conditions", "retry_budget",
                 "tool_api_privileges", "wall_time_budget"}
FORBIDDEN_CONTEXT_FIELDS = {"expected_result", "changed_prefixes", "oracle",
                            "mutation_class", "held_out_label", "acceptance_label"}
APP_VERSIONS = {"crm_synth": "crm-synth-1.0", "docs_synth": "docs-synth-1.0",
                "inventory_synth": "inventory-synth-1.0"}


def digest(data: Any) -> str:
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                     allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def implementation_hash() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def contains_forbidden_name(value: Any) -> bool:
    if isinstance(value, dict):
        return any(key in FORBIDDEN_CONTEXT_FIELDS or contains_forbidden_name(child)
                   for key, child in value.items())
    if isinstance(value, list):
        return any(contains_forbidden_name(child) for child in value)
    return False


def load_simulator():
    spec = importlib.util.spec_from_file_location("pilot_environment", SIMULATOR)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load simulator at {SIMULATOR}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.PilotEnvironment


def load_packets(path: Path = PACKETS) -> dict[str, dict[str, Any]]:
    packets: dict[str, dict[str, Any]] = {}
    attempt_ids: set[str] = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            packet = json.loads(line)
            context = validate_packet(packet)
            wid = context.get("workflow_id") if isinstance(context, dict) else None
            attempt_id = packet.get("attempt_id")
            if (not isinstance(packet, dict) or packet.get("arm") != "B" or
                    wid not in SPECS or wid in packets or
                    not isinstance(attempt_id, str) or not attempt_id.strip() or
                    attempt_id in attempt_ids):
                raise ValueError("invalid or duplicate B packet")
            packets[wid] = packet
            attempt_ids.add(attempt_id)
    if set(packets) != set(SPECS):
        raise ValueError("packet file must contain exactly the fixed B workflow set")
    for packet in packets.values():
        validate_packet(packet)
    return packets


def validate_packet(packet: dict[str, Any]) -> dict[str, Any]:
    allowed = {"arm", "attempt_id", "budget_configuration", "packet_version",
               "status", "task_context", "task_context_sha256"}
    if not isinstance(packet, dict) or set(packet) != allowed:
        raise ValueError("packet top-level fields do not match exact packet schema")
    if packet["arm"] != "B" or packet["packet_version"] != "1.0":
        raise ValueError("unsupported packet arm or version")
    if packet["status"] != "preparation_only_not_executable":
        raise ValueError("unsupported packet status")
    budget = packet["budget_configuration"]
    if not isinstance(budget, dict) or set(budget) != BUDGET_FIELDS or any(v is not None for v in budget.values()):
        raise ValueError("budget_configuration must have exact keys and all null values")
    attempt_id = packet["attempt_id"]
    if not isinstance(attempt_id, str) or not attempt_id.strip():
        raise ValueError("attempt_id must be a nonempty string")
    context = packet["task_context"]
    if not isinstance(context, dict):
        raise ValueError("task_context must be an object")
    if set(context) != CONTEXT_FIELDS or contains_forbidden_name(context):
        raise ValueError("task_context fields do not match exact preparation schema")
    fixture = context.get("baseline_fixture")
    if not isinstance(fixture, dict) or set(fixture) != {"path", "sha256"}:
        raise ValueError("baseline_fixture must contain exact path and sha256 fields")
    expected = packet["task_context_sha256"]
    if not isinstance(expected, str) or digest(context) != expected:
        raise ValueError("task_context_sha256 mismatch")
    return context


def _nonempty_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_batch_rows(wid: str, payload: dict[str, Any]) -> None:
    if wid == "CRM-04":
        rows, key, fields = payload["records"], "customer_id", {"customer_id", "name", "email", "city", "status"}
        types = {"customer_id": str, "name": str, "email": str, "city": str, "status": str}
    elif wid == "INV-04":
        rows, key, fields = payload["updates"], "sku", {"sku", "quantity"}
        types = {"sku": str, "quantity": int}
    else:
        return
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} batch must be a nonempty list")
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError(f"{key} row does not match exact schema")
        for field, typ in types.items():
            value = row[field]
            if typ is int:
                if type(value) is not int:
                    raise ValueError(f"{field} must be an integer")
            elif not _nonempty_text(value):
                raise ValueError(f"{field} must be nonempty text")
        ident = row[key]
        if ident in seen:
            raise ValueError(f"duplicate {key} in batch")
        seen.add(ident)


def execute(packet: dict[str, Any], environment: Any, packet_path: Path = PACKETS) -> dict[str, Any]:
    """Run exactly one allowlisted operation and return an auditable record."""
    attempt_id = packet.get("attempt_id") if isinstance(packet, dict) else None
    context = packet.get("task_context") if isinstance(packet, dict) else None
    wid = context.get("workflow_id") if isinstance(context, dict) else None
    before = environment.state_hash()
    trace_start = len(environment.execution_trace)
    result = None
    error = None
    try:
        context = validate_packet(packet)
        wid = context.get("workflow_id")
        if wid not in SPECS:
            raise ValueError("workflow is not on the fixed allowlist")
        app, channel, keys = SPECS[wid]
        if context.get("application_id") != app or environment.app_id != app:
            raise ValueError("packet/environment application mismatch")
        expected_fixture = f"fixtures/{app}_v1.json"
        actual_fixture_hash = file_hash(environment.fixture)
        if (context.get("application_version") != APP_VERSIONS[app] or
                context["baseline_fixture"].get("path") != expected_fixture or
                context["baseline_fixture"].get("sha256") != actual_fixture_hash):
            raise ValueError("packet fixture/version does not match fresh environment")
        if context.get("channel") != channel:
            raise ValueError("packet channel differs from fixed workflow channel")
        payload = context.get("input_payload")
        if not isinstance(payload, dict) or set(payload) != keys:
            raise ValueError("input payload does not match exact workflow shape")
        validate_batch_rows(wid, payload)
        # UI-channel packet requests are explicitly mapped to simulator API
        # calls: simulator API execution is not rendered-UI parity.
        result = environment.run(wid, payload, channel=channel, retries=0)
    except Exception as exc:  # preserve actual simulator/validation failure
        error = {"type": type(exc).__name__, "message": str(exc)}
    after = environment.state_hash()
    return {
        "attempt_id": attempt_id,
        "workflow_id": wid,
        "implementation_version": VERSION,
        "implementation_sha256": implementation_hash(),
        "study_stage": "engineering_smoke",
        "assigned_arm": "test_double",
        "execution_mode": "preparation_packet_engineering_only",
        "claim_eligible_as_arm_result": False,
        "packet_file_sha256": file_hash(packet_path),
        "simulator_source_sha256": file_hash(SIMULATOR),
        "fixture_sha256": file_hash(environment.fixture),
        "application_version": APP_VERSIONS.get(SPECS.get(wid, (None,))[0]),
        "before_state_sha256": before,
        "after_state_sha256": after,
        "result": result,
        "error": error,
        "execution_trace": environment.execution_trace[trace_start:],
        "input_provenance": {
            "B_packet_file_sha256": file_hash(packet_path),
            "simulator_source_sha256": file_hash(SIMULATOR),
            "fixture_sha256": file_hash(environment.fixture),
            "application_version": APP_VERSIONS.get(environment.app_id),
            "adapter_source_sha256": implementation_hash(),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow_id", choices=sorted(SPECS))
    parser.add_argument("--packets", type=Path, default=PACKETS)
    args = parser.parse_args()
    packet = load_packets(args.packets)[args.workflow_id]
    PilotEnvironment = load_simulator()
    app = SPECS[args.workflow_id][0]
    print(json.dumps(execute(packet, PilotEnvironment(app), args.packets), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
