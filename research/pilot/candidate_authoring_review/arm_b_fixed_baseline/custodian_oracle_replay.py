"""Custodian-only oracle comparison for the isolated arm-B engineering adapter."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PACKAGE = Path(__file__).resolve().parent
PROJECT = Path(__file__).resolve().parents[4]
WORKSPACE = PACKAGE / "workspace"
IMPLEMENTATION = WORKSPACE / "implementation"
PACKETS = PACKAGE / "public_inputs" / "B_task_packets.jsonl"
SIMULATOR_SNAPSHOT = PACKAGE / "public_inputs" / "prototype" / "pilot_environment.py"
PROJECT_ENVIRONMENT = PROJECT / "prototype" / "pilot_environment.py"
TASK_SPECS = PROJECT / "research" / "pilot" / "task_specs.json"
OUTPUT = PACKAGE / "custodian_oracle_review.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle

spec = importlib.util.spec_from_file_location("isolated_arm_b_adapter", IMPLEMENTATION / "adapter.py")
if spec is None or spec.loader is None:
    raise RuntimeError("cannot import isolated arm-B adapter")
adapter = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = adapter
spec.loader.exec_module(adapter)


def run() -> dict[str, Any]:
    packets = adapter.load_packets(PACKETS)
    tasks = json.loads(TASK_SPECS.read_text(encoding="utf-8"))["tasks"]
    if sha(SIMULATOR_SNAPSHOT) != sha(PROJECT_ENVIRONMENT):
        raise AssertionError("authoring-time simulator snapshot differs from the project simulator")

    rows = []
    for workflow_id in sorted(tasks):
        task = tasks[workflow_id]
        packet = packets[workflow_id]
        environment = PilotEnvironment(adapter.SPECS[workflow_id][0])
        before = copy.deepcopy(environment.state)
        record = adapter.execute(packet, environment, PACKETS)
        after = copy.deepcopy(environment.state)
        error = None if record["error"] is None else record["error"]["message"]
        comparison = oracle(
            before, after, record["result"], task["expected_result"],
            task["changed_prefixes"], task["expected_after_state_sha256"], error=error,
        )
        operation_events = [event for event in record["execution_trace"]
                            if event.get("event_type") == "operation"]
        passed = (
            record["error"] is None
            and comparison["success"]
            and comparison["exact_state_match"]
            and comparison["expected_paths_present"]
            and len(operation_events) == 1
            and operation_events[0].get("outcome") == "succeeded"
        )
        rows.append({
            "workflow_id": workflow_id,
            "attempt_id": record["attempt_id"],
            "passed": passed,
            "oracle_version": comparison["oracle_version"],
            "task_success": comparison["success"],
            "exact_state_match": comparison["exact_state_match"],
            "expected_paths_present": comparison["expected_paths_present"],
            "operation_event_count": len(operation_events),
            "before_state_sha256": record["before_state_sha256"],
            "after_state_sha256": record["after_state_sha256"],
        })
    if len(rows) != 12 or not all(row["passed"] for row in rows):
        raise AssertionError("arm-B custodian oracle comparison failed")

    # Check the separate fixed baseline's behavior under the functional breaking rename.
    crm04_env = PilotEnvironment("crm_synth")
    crm04_env.mutate("field_rename", "breaking")
    pre_failure_hash = crm04_env.state_hash()
    failure_record = adapter.execute(packets["CRM-04"], crm04_env, PACKETS)
    post_failure_hash = crm04_env.state_hash()
    failure_events = [event for event in failure_record["execution_trace"]
                      if event.get("event_type") == "operation"]
    rename_failure_passed = (
        failure_record["error"] is not None
        and failure_record["error"]["message"] == "API contract drift"
        and pre_failure_hash == post_failure_hash
        and len(failure_events) == 1
        and failure_events[0].get("outcome") == "failed"
        and failure_events[0].get("changed_paths") == []
    )
    if not rename_failure_passed:
        raise AssertionError("fixed CRM-04 artifact did not fail safely under functional rename")

    nested_packet = copy.deepcopy(packets["CRM-01"])
    nested_packet["task_context"]["public_documents"] = [
        {"title": "synthetic document", "metadata": {"oracle": "must be rejected"}}
    ]
    nested_packet["task_context_sha256"] = adapter.digest(nested_packet["task_context"])
    nested_environment = PilotEnvironment("crm_synth")
    nested_before = nested_environment.state_hash()
    nested_record = adapter.execute(nested_packet, nested_environment, PACKETS)
    nested_after = nested_environment.state_hash()
    nested_operation_events = [event for event in nested_environment.execution_trace
                               if event.get("event_type") == "operation"]
    nested_forbidden_passed = (
        nested_record["error"] is not None
        and nested_record["execution_trace"] == []
        and not nested_operation_events
        and nested_before == nested_after
    )
    if not nested_forbidden_passed:
        raise AssertionError("recomputed packet with nested forbidden key did not reject before dispatch")

    report = {
        "review": "custodian oracle comparison of an isolated AI-authored fixed-baseline test-double adapter",
        "result": "pass",
        "baseline_workflows_passed": len(rows),
        "baseline_workflows_total": 12,
        "baseline_rows": rows,
        "functional_field_rename_failure": {
            "passed": rename_failure_passed,
            "workflow_id": "CRM-04",
            "mutation": "field_rename/breaking via PilotEnvironment.mutate",
            "error": failure_record["error"],
            "operation_event_count": len(failure_events),
            "state_unchanged": pre_failure_hash == post_failure_hash,
            "before_state_sha256": pre_failure_hash,
            "after_state_sha256": post_failure_hash,
        },
        "custodian_nested_forbidden_key_probe": {
            "passed": nested_forbidden_passed,
            "location": "task_context.public_documents[0].metadata.oracle",
            "context_digest_recomputed": True,
            "operation_event_count": len(nested_operation_events),
            "execution_trace": nested_record["execution_trace"],
            "error": nested_record["error"],
            "state_unchanged": nested_before == nested_after,
            "before_state_sha256": nested_before,
            "after_state_sha256": nested_after,
        },
        "pinned_inputs": {
            "arm_b_packet_file_sha256": sha(PACKETS),
            "adapter_source_sha256": sha(IMPLEMENTATION / "adapter.py"),
            "verification_script_sha256": sha(IMPLEMENTATION / "verify_and_run.py"),
            "author_run_jsonl_sha256": sha(IMPLEMENTATION / "fixed_b_v1_run.jsonl"),
            "negative_report_sha256": sha(IMPLEMENTATION / "negative_no_write_report.json"),
            "author_simulator_snapshot_sha256": sha(SIMULATOR_SNAPSHOT),
            "project_simulator_sha256": sha(PROJECT_ENVIRONMENT),
            "task_specs_sha256": sha(TASK_SPECS),
        },
        "interpretation": [
            "The authoring context received only B packets, synthetic fixtures, and the simulator source; it did not receive expected outputs or task-oracle files.",
            "This report compares the fixed adapter's outputs with the project-authored oracle after authoring was complete.",
            "The adapter delegates task behavior to the shared Python simulator. UI-labelled workflows invoke that simulator API, not a browser.",
            "This is a test-double engineering comparison, not an implemented independent B study arm, parity review, participant result, or causal contrast.",
            "Budgets remain null; no cost, latency, human effort, or real-world reliability inference is supported.",
        ],
        "claim_eligible_as_arm_result": False,
    }
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8")
    print(f"custodian oracle comparison: {len(rows)}/{len(rows)}; rename failure: pass")
    print(f"report sha256: {sha(OUTPUT)}")
    return report


if __name__ == "__main__":
    run()
