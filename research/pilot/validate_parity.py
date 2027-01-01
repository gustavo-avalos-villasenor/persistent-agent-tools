"""Validate completeness and eligibility logic in comparator-parity reviews."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = {"M", "A", "B", "C", "D"}
PARITY_FIELDS = {
    "same_user_goal", "same_public_docs", "same_baseline_ui_observations",
    "same_baseline_api_observations", "same_input_data_partition",
    "same_model_version_if_applicable", "same_inference_settings",
    "same_application_version", "same_compute_budget", "same_network_conditions",
    "same_retry_budget", "same_wall_time_budget", "same_tool_api_privileges",
    "same_authorization_policy", "same_approval_gate",
    "same_initial_environment_information", "same_exploration_budget",
}
REQUIRED_EQUAL_FIELDS = PARITY_FIELDS


def validate_rows(rows: list[dict[str, str]]) -> tuple[list[str], int]:
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    by_workflow: dict[str, list[dict[str, str]]] = {}
    assessed_workflows = 0
    for index, row in enumerate(rows, 1):
        wid, arm = row.get("workflow_id", ""), row.get("arm", "")
        label = f"{wid}/{arm}" if wid and arm else f"row {index}"
        key = (wid, arm)
        if key in seen:
            errors.append(f"{label}: duplicate workflow/arm row")
        seen.add(key)
        by_workflow.setdefault(wid, []).append(row)
        status = row.get("status", "")
        values = [row.get(field, "").strip().lower() for field in PARITY_FIELDS]
        has_answers = any(v not in {"", "todo", "planned", "not assessed"} for v in values)
        if status == "assessed":
            missing = [field for field in PARITY_FIELDS if not row.get(field, "").strip()]
            if missing:
                errors.append(f"{label}: assessed row missing {','.join(sorted(missing))}")
            invalid = [(field, row.get(field, "").strip().lower()) for field in PARITY_FIELDS
                       if row.get(field, "").strip().lower() not in {"yes", "no", "n/a"}]
            if invalid:
                errors.append(f"{label}: invalid parity values {invalid}")
            n_a_fields = [field for field in PARITY_FIELDS
                          if row.get(field, "").strip().lower() == "n/a"]
            if n_a_fields and not row.get("nonapplicability_reason", "").strip():
                errors.append(f"{label}: N/A parity fields need nonapplicability_reason ({','.join(sorted(n_a_fields))})")
            eligible = row.get("eligible_for_primary_contrast", "").strip().lower()
            if eligible not in {"yes", "no"}:
                errors.append(f"{label}: assessed row needs eligible_for_primary_contrast yes/no")
            if not row.get("reviewer_code", "").strip():
                errors.append(f"{label}: assessed row needs reviewer_code")
            if not row.get("evidence_reference", "").strip():
                errors.append(f"{label}: assessed row needs evidence_reference")
            if eligible == "no" and not row.get("capability_mismatch_description", "").strip():
                errors.append(f"{label}: ineligible contrast needs mismatch description")
            if eligible == "yes":
                mismatches = [field for field in REQUIRED_EQUAL_FIELDS if
                              row.get(field, "").strip().lower() == "no" or
                              (row.get(field, "").strip().lower() == "n/a" and
                               not row.get("nonapplicability_reason", "").strip())]
                if mismatches:
                    errors.append(f"{label}: eligible contrast has parity mismatches {','.join(sorted(mismatches))}")
        elif status.startswith("planned") or status == "not assessed":
            if has_answers:
                errors.append(f"{label}: contains answers but status is not assessed")
        else:
            errors.append(f"{label}: unknown review status {status!r}")

    for wid, group in by_workflow.items():
        arms = {row.get("arm", "") for row in group}
        if arms != ARMS:
            errors.append(f"{wid}: expected exactly five arms M/A/B/C/D, got {sorted(arms)}")
        if len(group) == 5 and all(row.get("status") == "assessed" for row in group):
            assessed_workflows += 1
    return errors, assessed_workflows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=ROOT / "comparator_parity_checklist.csv")
    args = parser.parse_args()
    with args.file.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    errors, assessed = validate_rows(rows)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Comparator-parity structure passed: {assessed}/{len(rows)//5} workflows assessed.")
    print("No causal parity conclusion follows from a structurally valid checklist.")


if __name__ == "__main__":
    main()
