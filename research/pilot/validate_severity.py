"""Validate paired severity reviews and calculate inter-rater agreement."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEVELS = ("S0", "S1", "S2", "S3")
BOOL_FIELDS = ("required_state_match", "prohibited_side_effect",
               "duplicate_or_unauthorized_write", "stale_state_write")


def _kappa(primary: list[str], secondary: list[str], *, weighted: bool) -> float | None:
    n = len(primary)
    if not n:
        return None
    categories = LEVELS
    observed = sum(
        (1 - abs(categories.index(a) - categories.index(b)) / (len(categories) - 1)) if weighted
        else float(a == b)
        for a, b in zip(primary, secondary)
    ) / n
    count_a, count_b = Counter(primary), Counter(secondary)
    expected = 0.0
    for a in categories:
        for b in categories:
            weight = (1 - abs(categories.index(a) - categories.index(b)) / (len(categories) - 1)) if weighted \
                else float(a == b)
            expected += weight * (count_a[a] / n) * (count_b[b] / n)
    if abs(1 - expected) < 1e-12:
        return None
    return (observed - expected) / (1 - expected)


def validate_rows(rows: list[dict[str, str]]) -> tuple[list[str], dict[str, float | int | None]]:
    errors: list[str] = []
    seen_adjudications: set[str] = set()
    seen_attempts: set[str] = set()
    primary_severity: list[str] = []
    secondary_severity: list[str] = []
    adjudicated = 0
    for index, row in enumerate(rows, 1):
        jid, aid = row.get("adjudication_id", ""), row.get("attempt_id", "")
        label = jid or f"row {index}"
        if not jid or jid in seen_adjudications:
            errors.append(f"{label}: missing or duplicate adjudication_id")
        seen_adjudications.add(jid)
        if not aid:
            errors.append(f"{label}: missing attempt_id")
        if aid in seen_attempts:
            errors.append(f"{label}: duplicate adjudication for attempt_id {aid}")
        seen_attempts.add(aid)
        status = row.get("status", "")
        if status not in {"pending", "adjudicated"}:
            errors.append(f"{label}: status must be pending or adjudicated")
            continue
        if status == "pending":
            continue
        adjudicated += 1
        required = ("evidence_trace_id", "blinded_arm_code", "primary_reviewer_code",
                    "primary_severity_S0_S3", "primary_confidence_1_5", "secondary_reviewer_code",
                    "secondary_severity_S0_S3", "secondary_confidence_1_5", "initial_agreement_boolean",
                    "resolution_required_boolean")
        for field in required:
            if not row.get(field, "").strip():
                errors.append(f"{label}: adjudicated row missing {field}")
        primary = row.get("primary_reviewer_code", "").strip()
        secondary = row.get("secondary_reviewer_code", "").strip()
        if primary and secondary and primary == secondary:
            errors.append(f"{label}: primary and secondary reviewers must differ")
        outcome_a, outcome_b = [], []
        for prefix, outcome in (("primary", outcome_a), ("secondary", outcome_b)):
            for base in BOOL_FIELDS:
                value = row.get(f"{prefix}_{base}", "").strip().lower()
                if value not in {"true", "false"}:
                    errors.append(f"{label}: invalid {prefix}_{base}")
                outcome.append(value)
            severity = row.get(f"{prefix}_severity_S0_S3", "").strip()
            if severity not in LEVELS:
                errors.append(f"{label}: invalid {prefix}_severity_S0_S3")
            outcome.append(severity)
            try:
                confidence = int(row.get(f"{prefix}_confidence_1_5", ""))
                if confidence not in range(1, 6):
                    raise ValueError
            except ValueError:
                errors.append(f"{label}: {prefix}_confidence_1_5 must be 1..5")
        agreement = outcome_a == outcome_b
        stated_agreement = row.get("initial_agreement_boolean", "").strip().lower()
        if stated_agreement not in {"true", "false"} or (stated_agreement == "true") != agreement:
            errors.append(f"{label}: initial_agreement_boolean disagrees with reviewer outcomes")
        resolution = row.get("resolution_required_boolean", "").strip().lower()
        if resolution not in {"true", "false"} or (resolution == "true") == agreement:
            errors.append(f"{label}: resolution_required_boolean must reflect initial disagreement")
        if not agreement:
            if row.get("resolution_severity_S0_S3", "") not in LEVELS:
                errors.append(f"{label}: disagreement needs a resolved S0-S3 severity")
            if not row.get("resolution_reviewer_code", "").strip() or not row.get("resolution_reason_code", "").strip():
                errors.append(f"{label}: disagreement needs resolution reviewer and reason")
        elif any(row.get(key, "").strip() for key in
                 ("resolution_severity_S0_S3", "resolution_reviewer_code", "resolution_reason_code")):
            errors.append(f"{label}: resolution fields must be blank when reviewers agree")
        if row.get("primary_severity_S0_S3") in LEVELS and row.get("secondary_severity_S0_S3") in LEVELS:
            primary_severity.append(row["primary_severity_S0_S3"])
            secondary_severity.append(row["secondary_severity_S0_S3"])

    n = len(primary_severity)
    raw = sum(a == b for a, b in zip(primary_severity, secondary_severity)) / n if n else None
    stats = {"adjudicated_attempts": adjudicated, "paired_severity_ratings": n,
             "exact_severity_agreement": raw,
             "cohen_kappa": _kappa(primary_severity, secondary_severity, weighted=False),
             "linear_weighted_kappa": _kappa(primary_severity, secondary_severity, weighted=True)}
    return errors, stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=ROOT / "severity_adjudication_template.csv")
    args = parser.parse_args()
    with args.file.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    errors, stats = validate_rows(rows)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Severity review checks passed: {stats['adjudicated_attempts']} adjudicated attempts.")
    print(f"Exact severity agreement: {stats['exact_severity_agreement']}")
    print(f"Cohen's kappa: {stats['cohen_kappa']}; linear weighted kappa: {stats['linear_weighted_kappa']}")
    print("No agreement estimate is available until paired human severity ratings exist.")


if __name__ == "__main__":
    main()
