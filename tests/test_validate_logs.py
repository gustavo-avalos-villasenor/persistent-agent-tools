import csv
import unittest
from pathlib import Path

from research.pilot.validate_logs import validate_rows

ROOT = Path(__file__).resolve().parents[1] / "research" / "pilot"


def headers(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        return next(csv.reader(f))


def empty_row(name, **values):
    row = {key: "" for key in headers(name)}
    row.update(values)
    return row


class PilotLogValidationTests(unittest.TestCase):
    def sample(self):
        attempt = empty_row(
            "attempt_log_template.csv", attempt_id="A-001", study_stage="feasibility_pilot",
            assigned_arm="A", workflow_id="CRM-01", input_instance_id="I-001",
            start_utc="2026-11-22T10:00:00Z", end_utc="2026-11-22T10:02:00Z",
            assigned_attempt_status="completed", success_boolean="true", oracle_version="oracle-1",
            severity_level="S0", safety_stop_boolean="false", latency_ms="1200",
            input_tokens="100", output_tokens="20", api_cost_currency="0.01",
            human_minutes_total="2.0", retry_count="0", total_steps="3",
        )
        activity = empty_row(
            "human_activity_log_template.csv", activity_id="H-001", attempt_id="A-001",
            participant_code="P-TEST", role_code="operator", artifact_version="v1",
            activity_code="operation", start_utc="2026-11-22T10:00:00Z",
            stop_utc="2026-11-22T10:02:00Z", active_minutes="2.0",
            interruption_reason_code="none", observer_or_logger="OBSERVER-TEST",
            participant_confirmed_boolean="true", ethics_determination_id="ETH-TEST-ONLY",
        )
        adjudication = empty_row(
            "severity_adjudication_template.csv", adjudication_id="J-001", attempt_id="A-001",
            primary_reviewer_code="R-TEST-1", primary_severity_S0_S3="S0",
            primary_confidence_1_5="5", secondary_reviewer_code="R-TEST-2",
            secondary_severity_S0_S3="S0", status="adjudicated",
        )
        return attempt, activity, adjudication

    def validate(self, attempt, activity, adjudication):
        return validate_rows([attempt], [activity], [adjudication],
                             headers("attempt_log_template.csv"),
                             headers("human_activity_log_template.csv"),
                             headers("severity_adjudication_template.csv"))

    def test_valid_attempt_activity_and_adjudication_join(self):
        self.assertEqual(self.validate(*self.sample()), [])

    def test_rejects_orphan_activity_and_time_total_mismatch(self):
        attempt, activity, adjudication = self.sample()
        activity["attempt_id"] = "A-MISSING"
        attempt["human_minutes_total"] = "1.5"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("orphan attempt_id" in e for e in errors), errors)
        self.assertTrue(any("differs from activity sum" in e for e in errors), errors)

    def test_rejects_unsafe_or_malformed_attempt_values(self):
        attempt, activity, adjudication = self.sample()
        attempt["safety_stop_boolean"] = "true"
        attempt["assigned_attempt_status"] = "completed"
        attempt["success_boolean"] = "true"
        attempt["api_cost_currency"] = "-0.5"
        attempt["severity_level"] = "S4"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("safety stop must be unsuccessful" in e for e in errors), errors)
        self.assertTrue(any("api_cost_currency is negative" in e for e in errors), errors)
        self.assertTrue(any("invalid severity_level" in e for e in errors), errors)

    def test_rejects_non_finite_cost_measurements(self):
        attempt, activity, adjudication = self.sample()
        attempt["api_cost_currency"] = "NaN"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("api_cost_currency is not finite" in e for e in errors), errors)

    def test_rejects_incomplete_csv_header_even_when_templates_are_empty(self):
        errors = validate_rows([], [], [], ["attempt_id"], ["activity_id"], ["adjudication_id"])
        self.assertEqual(sum("missing CSV headers" in e for e in errors), 3)

    def test_accepts_separate_engineering_smoke_without_study_measurements(self):
        attempt = empty_row(
            "attempt_log_template.csv", attempt_id="SMOKE-001", study_stage="engineering_smoke",
            assigned_arm="test_double", workflow_id="CRM-01", input_instance_id="CTX-HASH",
            environment_version="crm-synth-1.0", tool_registry_version="direct-replay-test-double",
            assigned_attempt_status="completed", success_boolean="true", oracle_version="oracle-1",
            safety_stop_boolean="false", retry_count="0", execution_mode="engineering_test_double",
        )
        errors = validate_rows([attempt], [], [], headers("attempt_log_template.csv"),
                               headers("human_activity_log_template.csv"),
                               headers("severity_adjudication_template.csv"))
        self.assertEqual(errors, [])

    def test_engineering_smoke_status_must_match_success_outcome(self):
        attempt = empty_row(
            "attempt_log_template.csv", attempt_id="SMOKE-FAIL-001", study_stage="engineering_smoke",
            assigned_arm="test_double", workflow_id="CRM-01", input_instance_id="CTX-HASH",
            assigned_attempt_status="completed", success_boolean="false", oracle_version="oracle-1",
            safety_stop_boolean="false", retry_count="0", execution_mode="engineering_test_double",
        )
        errors = validate_rows([attempt], [], [], headers("attempt_log_template.csv"),
                               headers("human_activity_log_template.csv"),
                               headers("severity_adjudication_template.csv"))
        self.assertTrue(any("unsuccessful engineering smoke must be marked failed" in e for e in errors), errors)

    def test_engineering_smoke_stop_cannot_be_marked_completed(self):
        attempt = empty_row(
            "attempt_log_template.csv", attempt_id="SMOKE-STOP-001", study_stage="engineering_smoke",
            assigned_arm="test_double", workflow_id="CRM-01", input_instance_id="CTX-HASH",
            assigned_attempt_status="completed", success_boolean="false", oracle_version="oracle-1",
            safety_stop_boolean="true", retry_count="0", execution_mode="engineering_test_double",
        )
        errors = validate_rows([attempt], [], [], headers("attempt_log_template.csv"),
                               headers("human_activity_log_template.csv"),
                               headers("severity_adjudication_template.csv"))
        self.assertTrue(any("safety stop must be unsuccessful and marked stopped" in e for e in errors), errors)

    def test_test_double_arm_is_rejected_outside_engineering_stage(self):
        attempt, activity, adjudication = self.sample()
        attempt["assigned_arm"] = "test_double"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("invalid assigned_arm" in e for e in errors), errors)

    def test_human_pilot_attempt_still_requires_severity(self):
        attempt, activity, adjudication = self.sample()
        attempt["severity_level"] = ""
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("missing required fields severity_level" in e for e in errors), errors)

    def test_human_attempt_requires_explicit_total_time(self):
        attempt, activity, adjudication = self.sample()
        attempt["human_minutes_total"] = ""
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("missing required fields human_minutes_total" in e for e in errors), errors)

    def test_activity_requires_observer_and_interruption_code(self):
        attempt, activity, adjudication = self.sample()
        activity["observer_or_logger"] = ""
        activity["interruption_reason_code"] = ""
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("missing observer_or_logger" in e for e in errors), errors)
        self.assertTrue(any("missing interruption_reason_code" in e for e in errors), errors)

    def test_uninterrupted_activity_time_must_match_timestamp_interval(self):
        attempt, activity, adjudication = self.sample()
        activity["active_minutes"] = "1.0"
        attempt["human_minutes_total"] = "1.0"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("uninterrupted active_minutes differs" in e for e in errors), errors)

    def test_interrupted_activity_may_record_active_time_below_elapsed_time(self):
        attempt, activity, adjudication = self.sample()
        activity["stop_utc"] = "2026-11-22T10:10:00Z"
        activity["active_minutes"] = "2.0"
        activity["interruption_reason_code"] = "external_interruption"
        errors = self.validate(attempt, activity, adjudication)
        self.assertEqual(errors, [])

    def test_other_interruption_requires_redacted_note(self):
        attempt, activity, adjudication = self.sample()
        activity["interruption_reason_code"] = "other"
        errors = self.validate(attempt, activity, adjudication)
        self.assertTrue(any("other interruption requires" in e for e in errors), errors)
        activity["notes_redacted"] = "scheduled call"
        self.assertEqual(self.validate(attempt, activity, adjudication), [])


if __name__ == "__main__":
    unittest.main()
