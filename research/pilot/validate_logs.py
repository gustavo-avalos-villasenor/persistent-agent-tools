"""Validate engineering-smoke or human-pilot CSV joins and basic invariants."""
from __future__ import annotations

import argparse
import csv
import math
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BOOL_VALUES = {"true", "false"}
ATTEMPT_STATUSES = {"completed", "failed", "stopped", "missing"}
SEVERITIES = {"S0", "S1", "S2", "S3"}
INTERRUPTION_CODES = {"none", "participant_break", "external_interruption",
                      "technical_interruption", "supervisor_interruption", "other"}
ARMS = {"M", "A", "B", "C", "D"}
STAGES = {"feasibility_pilot", "confirmatory", "engineering_smoke"}
WORKFLOW_IDS = {f"{app}-{n:02}" for app in ("CRM", "DOC", "INV") for n in range(1, 5)}
REQUIRED_HEADERS = {
    "attempt": {"attempt_id", "study_stage", "assigned_arm", "workflow_id", "input_instance_id",
                "start_utc", "end_utc", "assigned_attempt_status", "success_boolean", "oracle_version",
                "severity_level", "safety_stop_boolean", "latency_ms", "input_tokens", "output_tokens",
                "api_cost_currency", "compute_cost_currency", "infrastructure_cost_currency",
                "human_minutes_total", "retry_count"},
    "activity": {"activity_id", "attempt_id", "participant_code", "role_code", "artifact_version",
                 "activity_code", "start_utc", "stop_utc", "active_minutes",
                 "participant_confirmed_boolean", "ethics_determination_id"},
    "adjudication": {"adjudication_id", "attempt_id", "primary_reviewer_code",
                     "primary_severity_S0_S3", "secondary_reviewer_code",
                     "secondary_severity_S0_S3", "status"},
}


def _load(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError(f"missing CSV header: {path}")
        return list(reader.fieldnames), list(reader)


def _number(value: str, field: str, row_id: str, errors: list[str], *, integer: bool = False) -> float | int | None:
    if value == "":
        return None
    try:
        parsed = int(value) if integer else float(value)
    except ValueError:
        errors.append(f"{row_id}: {field} is not numeric")
        return None
    if isinstance(parsed, float) and not math.isfinite(parsed):
        errors.append(f"{row_id}: {field} is not finite")
        return None
    if parsed < 0:
        errors.append(f"{row_id}: {field} is negative")
    return parsed


def _timestamp(value: str, field: str, row_id: str, errors: list[str]) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        errors.append(f"{row_id}: {field} is not ISO-8601")
        return None
    if parsed.tzinfo is None:
        errors.append(f"{row_id}: {field} lacks a timezone")
    return parsed


def validate_rows(attempt_rows, activity_rows, adjudication_rows,
                  attempt_fields, activity_fields, adjudication_fields) -> list[str]:
    errors: list[str] = []
    for label, fields, required in (
        ("attempt", attempt_fields, REQUIRED_HEADERS["attempt"]),
        ("activity", activity_fields, REQUIRED_HEADERS["activity"]),
        ("adjudication", adjudication_fields, REQUIRED_HEADERS["adjudication"]),
    ):
        missing = required - set(fields)
        if missing:
            errors.append(f"{label}: missing CSV headers {','.join(sorted(missing))}")
    attempts: dict[str, dict[str, str]] = {}
    for index, row in enumerate(attempt_rows, 1):
        aid = row.get("attempt_id", "")
        label = aid or f"attempt row {index}"
        required_values = ["attempt_id", "assigned_arm", "workflow_id", "assigned_attempt_status",
                           "success_boolean", "oracle_version", "safety_stop_boolean", "input_instance_id"]
        if row.get("study_stage") != "engineering_smoke":
            required_values.extend(["severity_level", "human_minutes_total"])
        missing = [key for key in required_values if not row.get(key, "")]
        if missing:
            errors.append(f"{label}: missing required fields {','.join(missing)}")
        if aid in attempts:
            errors.append(f"{label}: duplicate attempt_id")
        attempts[aid] = row
        if row.get("assigned_attempt_status") not in ATTEMPT_STATUSES:
            errors.append(f"{label}: invalid assigned_attempt_status")
        if row.get("study_stage") not in STAGES:
            errors.append(f"{label}: invalid study_stage")
        valid_arm = row.get("assigned_arm") in ARMS or (
            row.get("study_stage") == "engineering_smoke" and row.get("assigned_arm") == "test_double")
        if not valid_arm:
            errors.append(f"{label}: invalid assigned_arm")
        if row.get("workflow_id") not in WORKFLOW_IDS:
            errors.append(f"{label}: unknown workflow_id")
        if row.get("success_boolean", "").lower() not in BOOL_VALUES:
            errors.append(f"{label}: invalid success_boolean")
        if row.get("safety_stop_boolean", "").lower() not in BOOL_VALUES:
            errors.append(f"{label}: invalid safety_stop_boolean")
        severity = row.get("severity_level", "")
        if severity and severity not in SEVERITIES:
            errors.append(f"{label}: invalid severity_level")
        elif row.get("study_stage") != "engineering_smoke" and not severity:
            errors.append(f"{label}: invalid severity_level")
        if row.get("safety_stop_boolean", "").lower() == "true":
            if row.get("assigned_attempt_status") != "stopped" or row.get("success_boolean", "").lower() != "false":
                errors.append(f"{label}: safety stop must be unsuccessful and marked stopped")
        # Engineering rows are machine-derived from one oracle outcome, so their
        # terminal status must encode that outcome. Human attempts may complete
        # without task success, so retain their existing status semantics.
        if row.get("study_stage") == "engineering_smoke" and \
                row.get("safety_stop_boolean", "").lower() == "false":
            success = row.get("success_boolean", "").lower()
            status = row.get("assigned_attempt_status")
            if success == "true" and status != "completed":
                errors.append(f"{label}: successful engineering smoke must be marked completed")
            elif success == "false" and status != "failed":
                errors.append(f"{label}: unsuccessful engineering smoke must be marked failed")
        start = _timestamp(row.get("start_utc", ""), "start_utc", label, errors)
        end = _timestamp(row.get("end_utc", ""), "end_utc", label, errors)
        if start and end and end < start:
            errors.append(f"{label}: end_utc precedes start_utc")
        for key in ("latency_ms", "input_tokens", "output_tokens", "api_cost_currency",
                    "compute_cost_currency", "infrastructure_cost_currency", "human_minutes_total",
                    "rollback_recovery_minutes", "retry_count", "total_steps", "deterministic_steps",
                    "intervention_count", "repair_attempt_count", "change_detection_ms", "time_to_recovery_ms",
                    "eligible_component_count", "reused_component_count", "throughput_tasks_per_hour"):
            _number(row.get(key, ""), key, label, errors,
                    integer=key in {"input_tokens", "output_tokens", "retry_count", "total_steps",
                                    "deterministic_steps", "intervention_count", "repair_attempt_count",
                                    "change_detection_ms", "time_to_recovery_ms", "eligible_component_count",
                                    "reused_component_count"})
        if row.get("repair_accepted_boolean", "") and row["repair_accepted_boolean"].lower() not in BOOL_VALUES:
            errors.append(f"{label}: invalid repair_accepted_boolean")

    activity_ids: set[str] = set()
    activity_totals: dict[str, float] = {}
    participant_intervals: dict[str, list[tuple[datetime, datetime, str]]] = {}
    for index, row in enumerate(activity_rows, 1):
        aid = row.get("activity_id", "")
        label = aid or f"activity row {index}"
        if not aid or aid in activity_ids:
            errors.append(f"{label}: missing or duplicate activity_id")
        activity_ids.add(aid)
        attempt_id = row.get("attempt_id", "")
        if attempt_id not in attempts:
            errors.append(f"{label}: orphan attempt_id {attempt_id}")
        for key in ("participant_code", "role_code", "artifact_version", "activity_code",
                    "start_utc", "stop_utc", "active_minutes", "participant_confirmed_boolean",
                    "ethics_determination_id", "interruption_reason_code", "observer_or_logger"):
            if not row.get(key, ""):
                errors.append(f"{label}: missing {key}")
        start = _timestamp(row.get("start_utc", ""), "start_utc", label, errors)
        stop = _timestamp(row.get("stop_utc", ""), "stop_utc", label, errors)
        minutes = _number(row.get("active_minutes", ""), "active_minutes", label, errors)
        if start and stop:
            if stop < start:
                errors.append(f"{label}: stop_utc precedes start_utc")
            elif minutes is not None and minutes > (stop - start).total_seconds() / 60 + 0.01:
                errors.append(f"{label}: active_minutes exceeds elapsed interval")
            elif minutes is not None and row.get("interruption_reason_code") == "none" and \
                    abs(minutes - (stop - start).total_seconds() / 60) > 0.05:
                errors.append(f"{label}: uninterrupted active_minutes differs from elapsed interval")
            participant = row.get("participant_code", "")
            if participant and start.tzinfo is not None and stop.tzinfo is not None and stop >= start:
                participant_intervals.setdefault(participant, []).append((start, stop, label))
        interruption = row.get("interruption_reason_code", "")
        if interruption and interruption not in INTERRUPTION_CODES:
            errors.append(f"{label}: invalid interruption_reason_code")
        if interruption == "other" and not row.get("notes_redacted", "").strip():
            errors.append(f"{label}: other interruption requires a brief redacted note")
        if row.get("participant_confirmed_boolean", "").lower() not in BOOL_VALUES:
            errors.append(f"{label}: invalid participant_confirmed_boolean")
        elif row.get("participant_confirmed_boolean", "").lower() != "true":
            errors.append(f"{label}: participant time record is not confirmed")
        if attempt_id:
            activity_totals[attempt_id] = activity_totals.get(attempt_id, 0.0) + (minutes or 0.0)

    for participant, intervals in participant_intervals.items():
        intervals.sort(key=lambda item: (item[0], item[1], item[2]))
        previous_stop = None
        previous_label = None
        for start, stop, label in intervals:
            if previous_stop is not None and start < previous_stop:
                errors.append(
                    f"{label}: activity interval overlaps {previous_label} for participant {participant}"
                )
            if previous_stop is None or stop > previous_stop:
                previous_stop, previous_label = stop, label

    for aid, row in attempts.items():
        declared = _number(row.get("human_minutes_total", ""), "human_minutes_total", aid, errors)
        measured = activity_totals.get(aid, 0.0)
        if declared is not None and abs(declared - measured) > 0.01:
            errors.append(f"{aid}: human_minutes_total ({declared}) differs from activity sum ({measured})")

    adjudication_ids: set[str] = set()
    for index, row in enumerate(adjudication_rows, 1):
        jid = row.get("adjudication_id", "")
        label = jid or f"adjudication row {index}"
        if not jid or jid in adjudication_ids:
            errors.append(f"{label}: missing or duplicate adjudication_id")
        adjudication_ids.add(jid)
        if row.get("attempt_id", "") not in attempts:
            errors.append(f"{label}: orphan attempt_id {row.get('attempt_id', '')}")
        if row.get("primary_severity_S0_S3") and row["primary_severity_S0_S3"] not in SEVERITIES:
            errors.append(f"{label}: invalid primary_severity_S0_S3")
        if row.get("secondary_severity_S0_S3") and row["secondary_severity_S0_S3"] not in SEVERITIES:
            errors.append(f"{label}: invalid secondary_severity_S0_S3")
        if row.get("primary_confidence_1_5"):
            confidence = _number(row["primary_confidence_1_5"], "primary_confidence_1_5", label, errors, integer=True)
            if confidence is not None and confidence not in range(1, 6):
                errors.append(f"{label}: primary_confidence_1_5 outside 1..5")

    return errors


def validate_files(attempt_path: Path, activity_path: Path, adjudication_path: Path) -> tuple[int, int, int]:
    attempt_fields, attempts = _load(attempt_path)
    activity_fields, activities = _load(activity_path)
    adjudication_fields, adjudications = _load(adjudication_path)
    errors = validate_rows(attempts, activities, adjudications,
                           attempt_fields, activity_fields, adjudication_fields)
    if errors:
        raise ValueError("\n".join(errors))
    return len(attempts), len(activities), len(adjudications)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts", type=Path, default=ROOT / "attempt_log_template.csv")
    parser.add_argument("--activities", type=Path, default=ROOT / "human_activity_log_template.csv")
    parser.add_argument("--adjudications", type=Path, default=ROOT / "severity_adjudication_template.csv")
    args = parser.parse_args()
    counts = validate_files(args.attempts, args.activities, args.adjudications)
    print(f"Log validation passed: {counts[0]} attempts, {counts[1]} activities, {counts[2]} adjudications.")
    print("This validates data shape and joins only; it does not validate measurement accuracy or participant consent.")


if __name__ == "__main__":
    main()
