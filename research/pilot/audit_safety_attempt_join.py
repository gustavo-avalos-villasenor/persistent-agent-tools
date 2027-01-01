"""Audit one-to-one joins between engineering attempts and safety decisions."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ATTEMPTS = ROOT / "engineering_smoke_attempts_20261123_v2.csv"
SAFETY = ROOT / "engineering_pipeline_smoke_20261123_v2.jsonl"
OUT = ROOT / "safety_attempt_join_audit_20261123_v2.json"
SOURCE_PATHS = {
    "attempt_log_csv": ATTEMPTS,
    "safety_pipeline_jsonl": SAFETY,
    "packet_generator": ROOT / "arm_task_packets.py",
    "pilot_environment": ROOT.parent.parent / "prototype" / "pilot_environment.py",
    "safety_monitor": ROOT / "safety_monitor.py",
    "synthetic_harness": ROOT / "synthetic_harness.py",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSONL line {line_no}: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"JSONL line {line_no} is not an object")
        rows.append(value)
    return rows


def main() -> None:
    with ATTEMPTS.open(newline="", encoding="utf-8") as stream:
        attempts = list(csv.DictReader(stream))
    safety_rows = read_jsonl(SAFETY)
    attempt_by_id = {row.get("attempt_id", ""): row for row in attempts}
    safety_by_id = {row.get("attempt_id", ""): row for row in safety_rows}
    attempt_ids = set(attempt_by_id)
    safety_ids = set(safety_by_id)
    duplicate_attempt_ids = len(attempt_by_id) != len(attempts)
    duplicate_safety_ids = len(safety_by_id) != len(safety_rows)

    checks = {
        "attempt_ids_nonempty_unique": bool(attempt_ids) and "" not in attempt_ids and not duplicate_attempt_ids,
        "safety_attempt_ids_nonempty_unique": bool(safety_ids) and "" not in safety_ids and not duplicate_safety_ids,
        "attempt_and_safety_ids_match_one_to_one": attempt_ids == safety_ids,
        "all_attempts_are_engineering_test_double": all(
            row.get("study_stage") == "engineering_smoke"
            and row.get("assigned_arm") == "test_double"
            for row in attempts
        ),
        "all_safety_rows_are_ineligible_pipeline_smokes": all(
            row.get("scope") == "pipeline_smoke_only_not_human_or_agent_evidence"
            and row.get("claim_eligible_as_arm_result") is False
            and row.get("study_budget_claim") is False
            for row in safety_rows
        ),
    }
    per_attempt_consistency = {}
    for attempt_id in sorted(attempt_ids & safety_ids):
        attempt = attempt_by_id[attempt_id]
        safety = safety_by_id[attempt_id]
        decision = safety.get("safety_decision")
        stopped = decision == "stop"
        trace = safety.get("execution_trace")
        ok = (
            isinstance(decision, str) and decision in {"allow", "stop"}
            and isinstance(safety.get("safety_reason"), str)
            and bool(safety["safety_reason"])
            and safety.get("workflow_id") == attempt.get("workflow_id")
            and attempt.get("safety_stop_boolean", "").lower() == str(stopped).lower()
            and type(safety.get("success")) is bool
            and attempt.get("success_boolean", "").lower() == str(bool(safety["success"] and not stopped)).lower()
            and isinstance(trace, list)
            and all(isinstance(event, dict) for event in trace)
            and (not stopped or not any(event.get("event_type") == "operation" for event in trace))
        )
        per_attempt_consistency[attempt_id] = ok
    checks["linked_attempt_rows_reconcile_with_safety_decisions"] = (
        len(per_attempt_consistency) == len(attempts) and all(per_attempt_consistency.values())
    )

    source_hashes = {name: sha(path) for name, path in SOURCE_PATHS.items()}
    expected_source_keys = {
        "arm_task_packet_generator": "packet_generator",
        "pilot_environment": "pilot_environment",
        "safety_monitor": "safety_monitor",
        "synthetic_harness": "synthetic_harness",
    }
    source_pin_checks = {}
    stale_source_rows = []
    for index, row in enumerate(safety_rows, 1):
        recorded = row.get("source_sha256", {})
        for recorded_key, source_name in expected_source_keys.items():
            if recorded.get(recorded_key) != source_hashes[source_name]:
                stale_source_rows.append({"line": index, "source": source_name,
                                          "recorded": recorded.get(recorded_key),
                                          "current": source_hashes[source_name]})
    source_pin_checks["safety_rows_pin_current_source_hashes"] = not stale_source_rows
    checks.update(source_pin_checks)

    report = {
        "audit_version": "safety-attempt-join-audit-1",
        "classification": "synthetic_engineering_log_join_not_study_evidence",
        "attempt_count": len(attempts),
        "safety_record_count": len(safety_rows),
        "attempts_with_consistent_safety_decision": sum(per_attempt_consistency.values()),
        "checks": checks,
        "source_sha256": source_hashes,
        "stale_source_rows": stale_source_rows,
        "passed": all(checks.values()),
        "study_arm_eligible": False,
        "limitations": [
            "This is a one-record-per-attempt join for a direct-replay test double, not a distinct arm or per-action production safety-event ledger.",
            "All 60 engineering safety decisions are allow; stop-path reconciliation is checked structurally but no stopped row occurs in this dataset.",
            "The same project-authored harness and policy produce and audit these records; no independent review or human activity is represented.",
        ],
    }
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "attempts": len(attempts),
                      "safety_records": len(safety_rows), "checks": checks,
                      "stale_source_rows": len(stale_source_rows), "report": str(OUT)}, indent=2))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
