import csv
import unittest
from pathlib import Path

from research.pilot.validate_severity import validate_rows

ROOT = Path(__file__).resolve().parents[1] / "research" / "pilot"


def review(**values):
    with (ROOT / "severity_adjudication_template.csv").open(newline="", encoding="utf-8") as f:
        fields = next(csv.reader(f))
    row = {field: "" for field in fields}
    row.update(values)
    return row


class SeverityValidationTests(unittest.TestCase):
    def agreed_row(self):
        return review(
            adjudication_id="J-1", attempt_id="A-1", evidence_trace_id="T-1",
            blinded_arm_code="X", primary_reviewer_code="R-1",
            primary_required_state_match="true", primary_prohibited_side_effect="false",
            primary_duplicate_or_unauthorized_write="false", primary_stale_state_write="false",
            primary_severity_S0_S3="S0", primary_confidence_1_5="5",
            secondary_reviewer_code="R-2", secondary_required_state_match="true",
            secondary_prohibited_side_effect="false", secondary_duplicate_or_unauthorized_write="false",
            secondary_stale_state_write="false", secondary_severity_S0_S3="S0",
            secondary_confidence_1_5="4", initial_agreement_boolean="true",
            resolution_required_boolean="false", status="adjudicated",
        )

    def test_agreed_pair_validates_without_resolution(self):
        errors, stats = validate_rows([self.agreed_row()])
        self.assertEqual(errors, [])
        self.assertEqual(stats["adjudicated_attempts"], 1)
        self.assertEqual(stats["exact_severity_agreement"], 1.0)
        self.assertIsNone(stats["cohen_kappa"])

    def test_disagreement_requires_a_documented_resolution(self):
        row = self.agreed_row()
        row.update({"secondary_severity_S0_S3": "S2", "initial_agreement_boolean": "false",
                    "resolution_required_boolean": "true", "resolution_severity_S0_S3": "S1",
                    "resolution_reviewer_code": "R-3", "resolution_reason_code": "trace-review"})
        errors, stats = validate_rows([row])
        self.assertEqual(errors, [])
        self.assertEqual(stats["exact_severity_agreement"], 0.0)
        self.assertIsNotNone(stats["linear_weighted_kappa"])

    def test_detects_false_agreement_and_same_reviewer(self):
        row = self.agreed_row()
        row.update({"secondary_reviewer_code": "R-1", "secondary_severity_S0_S3": "S3"})
        errors, _ = validate_rows([row])
        self.assertTrue(any("reviewers must differ" in e for e in errors), errors)
        self.assertTrue(any("initial_agreement_boolean disagrees" in e for e in errors), errors)

    def test_rejects_duplicate_attempt_reviews(self):
        first = self.agreed_row()
        second = self.agreed_row()
        second["adjudication_id"] = "J-2"
        errors, _ = validate_rows([first, second])
        self.assertTrue(any("duplicate adjudication for attempt_id" in e for e in errors), errors)

    def test_empty_template_has_no_human_agreement_estimate(self):
        errors, stats = validate_rows([])
        self.assertEqual(errors, [])
        self.assertEqual(stats["adjudicated_attempts"], 0)
        self.assertIsNone(stats["exact_severity_agreement"])
        self.assertIsNone(stats["cohen_kappa"])


if __name__ == "__main__":
    unittest.main()
