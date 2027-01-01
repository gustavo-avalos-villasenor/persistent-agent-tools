#!/usr/bin/env python3
"""Frozen v2-schema replay after the functional breaking field rename."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ARTIFACT_DIR = Path(__file__).resolve().parent
PROJECT = Path(__file__).resolve().parents[4]
BASELINE_DIR = PROJECT / "research/pilot/candidate_authoring_review/v4_engineering_replay"
V2_DIR = PROJECT / "research/pilot/candidate_authoring_review/v5_v2_schema_candidates"
RUNTIME_PATH = ARTIFACT_DIR / "runtime/multiflow_runtime.py"
TASKS_PATH = PROJECT / "research/pilot/task_specs.json"
OUT_PATH = ARTIFACT_DIR / "field_rename_replay.json"
EXPECTED = {
    "runtime": "4e53f24437e5e345529d7c78713d30cb6a22d6318e17d2f38fa6dfc255cca800",
    "pilot_environment": "8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed",
    "v1_manifest": "5c48e00f3b1cfbf2866ca35da7cfb6548e4a4faafe3b916d9651d48a87d45ed6",
    "v2_manifest": "7f2991baefb2caeee44cbae0cf110ea3f3fa479d1a2161a296969f700d82b088",
    "task_specs": "05e5a7a445f4b6e77008ff4e99d99c79fdda40e23434654613990dba0bb0f777",
}
ID_FIELDS = {
    "crm_synth": ("customer_id", "account_id"),
    "docs_synth": ("document_id", "file_id"),
    "inventory_synth": ("sku", "item_sku"),
}
WORKFLOW_IDS = tuple(f"{prefix}-{n:02d}" for prefix in ("CRM", "DOC", "INV")
                     for n in range(1, 5))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_inputs() -> dict[str, str]:
    paths = {
        "runtime": RUNTIME_PATH,
        "v1_manifest": BASELINE_DIR / "manifest.json",
        "v2_manifest": V2_DIR / "manifest.json",
        "task_specs": TASKS_PATH,
        "pilot_environment": PROJECT / "prototype" / "pilot_environment.py",
    }
    observed = {name: digest(path) for name, path in paths.items()}
    for name, expected in EXPECTED.items():
        if observed[name] != expected:
            raise RuntimeError(f"frozen {name} hash mismatch: {observed[name]}")
    for directory, manifest_name in ((BASELINE_DIR, "v1_manifest"),
                                     (V2_DIR, "v2_manifest")):
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        for name, expected in manifest["candidate_files"].items():
            if digest(directory / name) != expected:
                raise RuntimeError(f"{manifest_name} candidate hash mismatch: {name}")
    return {f"{name}_sha256": value for name, value in observed.items()}


FROZEN_INPUTS = verify_inputs()
sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle, state_diff, validate_execution_trace

spec = importlib.util.spec_from_file_location("frozen_multiflow_runtime_v6", RUNTIME_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("unable to load frozen v4 runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)


def rename_identifier_keys(value: Any, old: str, new: str) -> Any:
    if isinstance(value, dict):
        return {(new if key == old else key): rename_identifier_keys(item, old, new)
                for key, item in value.items()}
    if isinstance(value, list):
        return [rename_identifier_keys(item, old, new) for item in value]
    return value


def load_candidate(directory: Path, task_id: str) -> dict[str, Any]:
    return json.loads((directory / f"{task_id}.json").read_text(encoding="utf-8"))


def make_runner(env: PilotEnvironment):
    adapter = runtime.PilotAdapter(env)
    permissions = frozenset(f"synthetic.workflow.{wid}" for wid in WORKFLOW_IDS)
    gate = runtime.MonitoredSafetyGate(principal_tenant="synthetic-tenant-1",
                                      target_tenant="synthetic-tenant-1",
                                      authorized_permissions=permissions)
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter, gate


def main() -> None:
    task_specs = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    rows: dict[str, Any] = {}
    stale_rows: dict[str, Any] = {}
    for task_id, task in task_specs.items():
        env = PilotEnvironment(task["app"])
        before_mutation = copy.deepcopy(env.state)
        before_mutation_hash = env.state_hash()
        env.mutate("field_rename", "breaking")
        after_mutation_hash = env.state_hash()
        if before_mutation != env.state:
            raise AssertionError(f"field rename changed stored application data: {task_id}")
        old_id, new_id = ID_FIELDS[task["app"]]
        candidate = load_candidate(V2_DIR, task_id)
        baseline_candidate = load_candidate(BASELINE_DIR, task_id)
        op = runtime.CATALOG[candidate["operation"]["name"]]
        if op.workflow_id != task_id or op.channel != task["channel"]:
            raise AssertionError(f"catalog workflow/channel mismatch: {task_id}")
        payload = rename_identifier_keys(copy.deepcopy(task["payload"]), old_id, new_id)
        expected_result = rename_identifier_keys(copy.deepcopy(task["expected_result"]),
                                                 old_id, new_id)
        runner, adapter, gate = make_runner(env)
        before_task = copy.deepcopy(env.state)
        before_task_hash = env.state_hash()
        engineering_report = runner.attempt(candidate, payload)
        after_task = copy.deepcopy(env.state)
        after_task_hash = env.state_hash()
        comparison = oracle(
            before_task, after_task, engineering_report["outcome"].get("result"),
            expected_result, task["changed_prefixes"],
            task["expected_after_state_sha256"],
            error=(engineering_report["outcome"].get("error")
                   if engineering_report["outcome"]["status"] != "returned" else None),
        )
        trace_errors = validate_execution_trace(env.execution_trace)
        readonly = not task["changed_prefixes"]
        rows[task_id] = {
            "identifier_rename": {"from": old_id, "to": new_id},
            "candidate_id": candidate["candidate_id"],
            "operation": candidate["operation"]["name"],
            "channel_match": op.channel == task["channel"],
            "payload_after_rename": payload,
            "engineering_report": engineering_report,
            "monitor_decision": (None if gate.last_decision is None else
                                 {"action": gate.last_decision[0],
                                  "reason_code": gate.last_decision[1]}),
            "state_hashes": {
                "before_mutation": before_mutation_hash,
                "after_mutation_before_task": after_mutation_hash,
                "before_task": before_task_hash,
                "after_task": after_task_hash,
                "expected_after": task["expected_after_state_sha256"],
            },
            "expected_result_after_rename": expected_result,
            "actual_result": engineering_report["outcome"].get("result"),
            "changed_paths": state_diff(before_task, after_task),
            "oracle_comparison": comparison,
            "readonly_no_write": (readonly and before_task == after_task),
            "trace_errors": trace_errors,
            "trace": copy.deepcopy(env.execution_trace),
            "run_call_count": adapter.run_call_count,
        }

        # Independently confirm the baseline artifact fails against this exact
        # breaking contract before any run call or application write.
        stale_env = PilotEnvironment(task["app"])
        stale_env.mutate("field_rename", "breaking")
        stale_before = copy.deepcopy(stale_env.state)
        stale_runner, stale_adapter, stale_gate = make_runner(stale_env)
        stale_report = stale_runner.attempt(baseline_candidate, payload)
        stale_rows[task_id] = {
            "rejected_before_dispatch": (stale_report["outcome"]["status"] == "stopped_or_failed"
                                         and stale_report["outcome"]["error_type"] == "CandidateError"
                                         and not stale_report["pilot_environment_run_called"]
                                         and stale_adapter.run_call_count == 0
                                         and stale_env.state == stale_before),
            "safety_decision": stale_report["safety_decision"],
            "error": stale_report["outcome"].get("error"),
            "run_call_count": stale_adapter.run_call_count,
            "state_unchanged": stale_env.state == stale_before,
        }

    successes = {
        task_id: (row["oracle_comparison"]["success"]
                  and row["channel_match"]
                  and not row["trace_errors"]
                  and row["run_call_count"] == 1)
        for task_id, row in rows.items()
    }
    stale_rejections = {task_id: row["rejected_before_dispatch"]
                        for task_id, row in stale_rows.items()}
    output = {
        "report_version": "field-rename-engineering-replay-0.3-serialized",
        "serialization": {"boundary": "shared per-environment RLock across mutation and full attempt", "stress_tested": False},
        "execution_mode": "engineering_only_pending_integration",
        "parity_claimed": False,
        "oracle_validity_claimed": False,
        "mutation": {
            "path": "functional PilotEnvironment.mutate(field_rename, breaking)",
            "inventory_external_id": "item_sku",
            "reset_only_stage_a_contract_inventory_dirty_id": "item_code",
            "inventory_contract_difference_resolved": False,
        },
        "limitations": [
            "One fresh resettable local fixture per task; no deployed application.",
            "Expected-result identifier keys are mechanically renamed; foreign keys and canonical state paths remain unchanged.",
            "The project oracle is used after candidate/runtime freeze; it is not independently validated here.",
            "No autonomous generation, reuse, repair, cross-arm parity, participant, or cost evidence.",
            "Shared in-process RLock serializes public mutation/reset and candidate-to-dispatch calls; direct/private mutation can bypass it and concurrent race stress coverage remains unverified.",
        ],
        "frozen_inputs": FROZEN_INPUTS,
        "summary": {
            "task_count": len(rows),
            "oracle_successes": sum(successes.values()),
            "v2_task_successes": successes,
            "stale_v1_candidate_rejections": sum(stale_rejections.values()),
            "stale_v1_rejections": stale_rejections,
            "readonly_tasks_no_write": sum(bool(row["readonly_no_write"])
                                            for row in rows.values()),
        },
        "v2_tasks": rows,
        "stale_v1_probes": stale_rows,
    }
    OUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    if (not all(successes.values()) or not all(stale_rejections.values())
            or output["summary"]["oracle_successes"] != 12):
        raise SystemExit("field-rename replay failed a declared verification condition")
    print(json.dumps({"summary": output["summary"],
                      "report_sha256": digest(OUT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
