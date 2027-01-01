"""Build oracle-free v7 candidate-authoring packets for all public workflows.

This packet builder intentionally reads only Stage A task inputs/contracts,
the frozen declarative runtime catalog, and public synthetic app schemas. It
never opens task_specs.json or sealed oracle targets.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
PROJECT = PILOT.parent.parent
STAGE_A = PILOT / "oracle_reset_review" / "stage_a"
RUNTIME_DIR = HERE / "v6_atomic_dispatch" / "runtime"
OUTPUT = HERE / "v7_ai_authoring_handoff"

sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(RUNTIME_DIR))
from prototype.pilot_environment import PilotEnvironment  # noqa: E402
from multiflow_runtime import CATALOG, TASK_ID, observe_app_schema  # noqa: E402

INPUTS = STAGE_A / "review_inputs.json"
CONTRACTS = STAGE_A / "task_contracts.md"
OLD_IDENTIFIER = {"crm_synth": "customer_id", "docs_synth": "document_id",
                  "inventory_synth": "sku"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _resolve(value: Any, identifier: str) -> Any:
    if value == "$id_field":
        return identifier
    if isinstance(value, list):
        return [_resolve(item, identifier) for item in value]
    if isinstance(value, dict):
        return {key: _resolve(item, identifier) for key, item in value.items()}
    return value


def _rename_identifier(value: Any, old: str, new: str) -> Any:
    if isinstance(value, list):
        return [_rename_identifier(item, old, new) for item in value]
    if not isinstance(value, dict):
        return value
    renamed = {}
    for key, item in value.items():
        output_key = new if key == old else key
        if output_key in renamed:
            raise ValueError(f"identifier rewrite collides at key {output_key!r}")
        renamed[output_key] = _rename_identifier(item, old, new)
    return renamed


def _task_contract_rows(text: str) -> dict[str, str]:
    rows = {}
    for workflow_id, contract in re.findall(r"\|\s*((?:CRM|DOC|INV)-\d{2})\s*\|\s*(.*?)\s*\|", text):
        if workflow_id in rows:
            raise ValueError(f"duplicate public task contract for {workflow_id}")
        rows[workflow_id] = contract
    return rows


def build_packet_set() -> dict[str, Any]:
    stage_inputs = json.loads(INPUTS.read_text(encoding="utf-8"))
    contract_text = CONTRACTS.read_text(encoding="utf-8")
    contracts = _task_contract_rows(contract_text)
    task_inputs = stage_inputs.get("task_inputs")
    if not isinstance(task_inputs, list) or len(task_inputs) != 12:
        raise ValueError("expected exactly 12 public Stage A task inputs")
    workflow_operations = {operation.workflow_id: (name, operation)
                           for name, operation in CATALOG.items()}
    packets = []
    for task in task_inputs:
        workflow_id = task["workflow_id"]
        if workflow_id not in workflow_operations or workflow_id not in contracts:
            raise ValueError(f"missing public operation or contract for {workflow_id}")
        _operation_name, operation = workflow_operations[workflow_id]
        app_id = task["app_id"]
        if app_id != operation.app:
            raise ValueError(f"app mismatch for {workflow_id}")
        for schema_version in (1, 2):
            env = PilotEnvironment(app_id)
            if schema_version == 2:
                # Provide the observed schema only; do not disclose the cause
                # or label of the change to the independent author.
                env.mutate("field_rename", "breaking")
            schema = observe_app_schema(
                env, env_snapshot=copy.deepcopy(env.env),
                state_snapshot=copy.deepcopy(env.state))
            identifier = schema["fields"][0]
            payload = copy.deepcopy(task["input_payload"])
            old_identifier = OLD_IDENTIFIER[app_id]
            if old_identifier != identifier:
                payload = _rename_identifier(payload, old_identifier, identifier)
            public_catalog = []
            for name, item in CATALOG.items():
                if item.app != app_id:
                    continue
                public_catalog.append({
                    "name": name,
                    "workflow_id": item.workflow_id,
                    "input_fields": [_resolve(field, identifier) for field in item.fields],
                    "bindings": _resolve(dict(item.bindings), identifier),
                    "channel": item.channel,
                    "consequence": item.consequence,
                })
            packet = {
                "packet_id": f"{workflow_id.lower()}-observed-contract-v{schema_version}",
                "workflow_id": workflow_id,
                "application_id": app_id,
                "channel": task["channel"],
                "user_goal": task["task_goal"],
                "input_payload": payload,
                "observed_application_schema": schema,
                "public_operation_catalog": public_catalog,
                "public_task_contract": contracts[workflow_id],
                "candidate_artifact_contract": {
                    "encoding": "declarative JSON data; executable source is forbidden",
                    "task_id": TASK_ID,
                    "candidate_id": f"{workflow_id}-observed-contract-v{schema_version}",
                    "artifact_version": 1,
                    "application_id": app_id,
                    "app_schema": schema,
                    "required_top_level_fields": sorted({
                        "candidate_id", "task_id", "artifact_version", "application_id",
                        "app_schema", "input_fields", "operation"}),
                    "input_fields_rule": "Select the exact field list of the chosen public operation.",
                    "operation_rule": "Choose one operation by matching the task goal and public task contract; copy its exact name and bindings.",
                },
                "design_constraints": [
                    "Return one candidate JSON object matching the exact artifact contract.",
                    "Use only one operation from the public operation catalog.",
                    "Do not add executable code, arbitrary dispatch names, or extra fields.",
                    "Do not request, infer, or include expected outputs, state diffs, oracle hashes, or sealed targets.",
                    "Treat the observed application schema as authoritative; do not infer why it has this version.",
                ],
                "information_boundary": "public task goal/contract, one task payload, observed app schema, and public operation catalog only",
            }
            packet["packet_sha256"] = canonical_hash(packet)
            packets.append(packet)
    return {
        "packet_set_version": "multiapp-ai-authoring-v7",
        "packet_count": len(packets),
        "task_count": len(task_inputs),
        "schema_observations_per_task": [1, 2],
        "source_sha256": {
            "stage_a_review_inputs": sha256(INPUTS),
            "public_task_contracts": sha256(CONTRACTS),
            "multiflow_runtime": sha256(RUNTIME_DIR / "multiflow_runtime.py"),
            "pilot_environment": sha256(PROJECT / "prototype" / "pilot_environment.py"),
            "stage_a_manifest": sha256(STAGE_A / "../manifest.json"),
            "packet_builder": sha256(Path(__file__).resolve()),
        },
        "generation_boundary": "builder reads public task inputs/contracts, operation catalog, and observed schemas; it does not read task_specs.json, expected results, changed paths, final-state hashes, or sealed Stage B",
        "candidate_authoring_is_not_claimed": "This is a frozen oracle-free handoff package, not a runtime LLM call or a study-arm result.",
        "packets": packets,
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    packet_set = build_packet_set()
    packet_path = OUTPUT / "authoring_packets.json"
    packet_path.write_text(json.dumps(packet_set, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    manifest = {
        "packet_set_sha256": sha256(packet_path),
        "author_brief_sha256": sha256(OUTPUT / "AUTHOR_BRIEF.md"),
        "handoff_readme_sha256": sha256(OUTPUT / "README.md"),
        "candidate_freezer_sha256": sha256(OUTPUT / "freeze_authored_candidates.py"),
        "packet_count": packet_set["packet_count"],
        "packet_ids": [packet["packet_id"] for packet in packet_set["packets"]],
        "source_sha256": packet_set["source_sha256"],
        "boundary": packet_set["generation_boundary"],
        "no_candidate_execution_or_oracle_comparison": True,
    }
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps({"output": str(packet_path), **manifest}, indent=2))


if __name__ == "__main__":
    main()
