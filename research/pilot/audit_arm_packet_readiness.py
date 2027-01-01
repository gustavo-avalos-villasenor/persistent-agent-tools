"""Audit whether preparation packets contain the inputs needed for arm execution.

This checks packet structure and field coverage only. It does not assess parity,
validate cited evidence, or execute an experimental arm.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKETS = ROOT / "arm_task_packets.jsonl"
OUTPUT = ROOT / "arm_packet_readiness_audit.json"
TASKS_PATH = ROOT / "task_specs.json"
EXPECTED_ARMS = {"M", "A", "B", "C", "D"}
REQUIRED_BUDGET_FIELDS = {
    "model_family_version", "inference_settings", "compute_budget",
    "network_conditions", "retry_budget", "wall_time_budget",
    "tool_api_privileges", "exploration_budget",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    packets = [json.loads(line) for line in PACKETS.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    expected_workflows = set(json.loads(TASKS_PATH.read_text(encoding="utf-8"))["tasks"])
    groups: dict[str, list[dict]] = defaultdict(list)
    for packet in packets:
        groups[packet.get("task_context", {}).get("workflow_id", "")].append(packet)

    duplicate_ids = len(packets) - len({p.get("attempt_id") for p in packets})
    dimension_counts = Counter()
    group_consistency = {}
    arm_counts = Counter(p.get("arm") for p in packets)
    for workflow_id, group in sorted(groups.items()):
        contexts = [p.get("task_context") for p in group]
        hashes = [p.get("task_context_sha256") for p in group]
        group_consistency[workflow_id] = {
            "packet_count": len(group),
            "exactly_one_per_arm": len(group) == 5 and {p.get("arm") for p in group} == EXPECTED_ARMS,
            "same_context_object": all(value == contexts[0] for value in contexts[1:]),
            "same_context_hash": len(set(hashes)) == 1,
        }
        context = contexts[0] if contexts and isinstance(contexts[0], dict) else {}
        if context.get("baseline_ui_observations") is None:
            dimension_counts["baseline_ui_observations_missing"] += len(group)
        if context.get("baseline_api_observations") is None:
            dimension_counts["baseline_api_observations_missing"] += len(group)
        if not context.get("public_documents"):
            dimension_counts["public_documents_empty"] += len(group)
        if not context.get("baseline_fixture"):
            dimension_counts["fixture_reference_missing"] += len(group)
        for packet in group:
            budgets = packet.get("budget_configuration", {})
            missing = REQUIRED_BUDGET_FIELDS - set(budgets)
            if missing or any(budgets.get(key) is None for key in REQUIRED_BUDGET_FIELDS):
                dimension_counts["budget_configuration_incomplete"] += 1
            if packet.get("status") == "preparation_only_not_executable":
                dimension_counts["preparation_only"] += 1
            if not packet.get("adapter_id"):
                dimension_counts["adapter_id_absent"] += 1
            if not packet.get("execution_artifact_ref"):
                dimension_counts["execution_artifact_absent"] += 1

    structure_valid = (
        len(packets) == len(expected_workflows) * len(EXPECTED_ARMS)
        and set(groups) == expected_workflows
        and all(count == len(expected_workflows) for count in arm_counts.values())
        and set(arm_counts) == EXPECTED_ARMS
        and duplicate_ids == 0
        and all(row["exactly_one_per_arm"] for row in group_consistency.values())
    )
    report = {
        "audit_version": "arm-packet-readiness-1",
        "scope": "structural field coverage and equal-context checks; no arm execution or parity judgment",
        "packet_file": PACKETS.name,
        "packet_file_sha256": sha256(PACKETS),
        "packet_count": len(packets),
        "workflow_count": len(groups),
        "arm_counts": dict(sorted(arm_counts.items())),
        "duplicate_attempt_ids": duplicate_ids,
        "packet_structure_valid": structure_valid,
        "workflow_groups": group_consistency,
        "coverage_counts_out_of_60": dict(sorted(dimension_counts.items())),
        "all_workflow_contexts_match_across_arms": all(
            row["exactly_one_per_arm"] and row["same_context_object"] and row["same_context_hash"]
            for row in group_consistency.values()),
        "arm_execution_ready": False,
        "parity_assessed_workflows": 0,
        "interpretation": (
            "Packets are equal over the fields currently populated, but contain no baseline UI/API observations, "
            "no public documents, null run budgets, and no arm adapter or execution artifact reference. "
            "They are not executable and cannot support parity assessment."
        ),
    }
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "packet_count", "workflow_count", "arm_counts", "duplicate_attempt_ids",
        "packet_structure_valid", "coverage_counts_out_of_60", "all_workflow_contexts_match_across_arms",
        "arm_execution_ready", "parity_assessed_workflows")}, indent=2))
    print(f"Report: {OUTPUT}")


if __name__ == "__main__":
    main()
