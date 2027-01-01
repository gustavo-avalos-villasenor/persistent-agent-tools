#!/usr/bin/env python3
"""Read-only integrity audit of the v9.2 lifecycle report and registry."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "run_v9_2"
REPORT = RUN / "lifecycle_report.json"
REGISTRY = RUN / "registry.json"


def canonical_digest(value: object) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    errors: list[str] = []
    candidates = registry["candidates"]
    if len(candidates) != 24:
        errors.append("candidate_count_not_24")
    if len(registry["active_by_contract"]) != 24:
        errors.append("contract_count_not_24")
    if len(registry["audit"]) != 24:
        errors.append("promotion_audit_count_not_24")
    ids: list[str] = []
    workflows: dict[str, int] = {}
    expected_audit: dict[str, tuple[str, str, str, str]] = {}
    for row in candidates:
        candidate = row["candidate"]
        cid = candidate["candidate_id"]
        ids.append(cid)
        workflows[row["workflow_id"]] = workflows.get(row["workflow_id"], 0) + 1
        if canonical_digest(candidate) != row["candidate_sha256"]:
            errors.append(f"candidate_digest_mismatch:{cid}")
        evidence = row["validation_evidence"]
        if evidence.get("passed") is not True:
            errors.append(f"promoted_without_pass:{cid}")
        if canonical_digest(evidence) != row["evidence_sha256"]:
            errors.append(f"evidence_digest_mismatch:{cid}")
        if registry["active_by_contract"].get(row["contract_key"]) != cid:
            errors.append(f"active_pointer_mismatch:{cid}")
        contract = {
            "workflow_id": row["workflow_id"],
            "task_id": candidate["task_id"],
            "application_id": candidate["application_id"],
            "app_schema": candidate["app_schema"],
            "input_fields": candidate["input_fields"],
            "operation": candidate["operation"],
        }
        if canonical_digest(contract) != row["contract_key"]:
            errors.append(f"contract_key_mismatch:{cid}")
        expected_audit[cid] = (row["candidate_sha256"], row["evidence_sha256"],
                               row["source_stage"], row["contract_key"])
        if row["source_stage"] == "stage1_baseline_v1" and not cid.endswith("v1"):
            errors.append(f"baseline_version_mismatch:{cid}")
        if row["source_stage"] == "stage2_repair_v2" and not cid.endswith("v2"):
            errors.append(f"repair_version_mismatch:{cid}")
    if len(set(ids)) != 24:
        errors.append("candidate_ids_not_unique")
    if set(workflows.values()) != {2} or len(workflows) != 12:
        errors.append("workflow_versions_not_exactly_two_each")
    observed_audit = {}
    for event in registry["audit"]:
        cid = event.get("candidate_id")
        if cid in observed_audit:
            errors.append(f"duplicate_promotion_audit:{cid}")
        observed_audit[cid] = (event.get("candidate_sha256"),
                               event.get("evidence_sha256"),
                               event.get("source_stage"),
                               event.get("contract_key"))
    if observed_audit != expected_audit:
        errors.append("promotion_audit_rows_do_not_match_registry_candidates")

    stages = report["stages"]
    for workflow, row in stages["schema_drift_and_stale_v1"].items():
        attempt = row["report"]
        if attempt["outcome"].get("error_type") != "CandidateError":
            errors.append(f"stale_rejection_wrong_error:{workflow}")
        if attempt.get("pilot_environment_run_called") or row["run_call_count"] != 0:
            errors.append(f"stale_candidate_dispatched:{workflow}")
        if not row["state_unchanged"] or not row["trace_unchanged"]:
            errors.append(f"stale_candidate_changed_state_or_trace:{workflow}")
        if row["no_v2_registry_match_before_repair"] is not True:
            errors.append(f"v2_contract_matched_before_repair:{workflow}")

    groups = {
        "baseline_validation": [v["validation"] for v in stages["baseline_v1_validation_and_admission"].values()],
        "baseline_registry_replay": [v["replay"] for v in stages["baseline_v1_registry_reuse"].values()],
        "repair_validation": [v["validation"] for v in stages["repair_v2_validation_registration_reuse"].values()],
        "repair_registry_replay": [v["registry_replay"] for v in stages["repair_v2_validation_registration_reuse"].values()],
    }
    for group, runs in groups.items():
        if len(runs) != 12 or not all(run["passed"] for run in runs):
            errors.append(f"run_group_failed:{group}")
        for run in runs:
            safety = run["engineering_report"].get("safety_decision") or {}
            if safety.get("action") != "allow" or run["run_call_count"] != 1:
                errors.append(f"dispatch_or_safety_mismatch:{group}")
            if run["trace_errors"]:
                errors.append(f"invalid_trace:{group}")

    summary = report["summary"]
    expected_counts = {
        "baseline_validation_passes": 12, "baseline_registered": 12,
        "baseline_registry_replays_passed": 12,
        "schema_drift_unmatched_before_repair": 12,
        "stale_v1_rejected_before_dispatch": 12,
        "repair_validation_passes": 12, "repair_candidates_registered": 12,
        "repair_registry_replays_passed": 12,
        "registry_candidate_versions": 24, "registry_contracts": 24,
        "registry_audit_events": 24,
    }
    for name, expected in expected_counts.items():
        if summary.get(name) != expected:
            errors.append(f"summary_mismatch:{name}")

    result = {
        "audit_version": "v9.2-registry-integrity-audit-1",
        "scope": "read-only consistency checks over frozen v9.2 outputs",
        "report_sha256": file_digest(REPORT),
        "registry_sha256": file_digest(REGISTRY),
        "candidate_versions": len(candidates),
        "workflow_count": len(workflows),
        "versions_per_workflow": workflows,
        "checked_run_groups": {name: len(rows) for name, rows in groups.items()},
        "independent_oracle_or_author_review": False,
        "errors": errors,
        "passed": not errors,
        "interpretation": "Integrity and internal consistency only; this is not independent semantic validation or a study-arm result.",
    }
    out = ROOT / "registry_qa_report.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
