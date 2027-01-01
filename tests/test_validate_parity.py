import csv
import unittest
from pathlib import Path

from research.pilot.validate_parity import PARITY_FIELDS, validate_rows

ROOT = Path(__file__).resolve().parents[1] / "research" / "pilot"
ARMS = ("M", "A", "B", "C", "D")


class ComparatorParityValidationTests(unittest.TestCase):
    def test_current_blank_checklist_is_unassessed_not_evidence(self):
        with (ROOT / "comparator_parity_checklist.csv").open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        errors, assessed = validate_rows(rows)
        self.assertEqual(errors, [])
        self.assertEqual(assessed, 0)

    def assessed_rows(self, retry_value="yes", eligible="yes"):
        rows = []
        for arm in ARMS:
            row = {field: "yes" for field in PARITY_FIELDS}
            row.update({"workflow_id": "CRM-01", "arm": arm, "status": "assessed",
                        "eligible_for_primary_contrast": eligible, "reviewer_code": "R-TEST",
                        "evidence_reference": "synthetic-review://test-evidence",
                        "capability_mismatch_description": "", "nonapplicability_reason": ""})
            if arm == "M":
                row["same_model_version_if_applicable"] = "n/a"
                row["nonapplicability_reason"] = "Manual arm has no model-version parameter."
            row["same_retry_budget"] = retry_value
            rows.append(row)
        return rows

    def test_accepts_complete_eligible_workflow_across_all_five_arms(self):
        errors, assessed = validate_rows(self.assessed_rows())
        self.assertEqual(errors, [])
        self.assertEqual(assessed, 1)

    def test_rejects_mismatch_when_contrast_is_marked_eligible(self):
        errors, assessed = validate_rows(self.assessed_rows(retry_value="no"))
        self.assertEqual(assessed, 1)
        self.assertTrue(any("eligible contrast has parity mismatches" in e for e in errors), errors)

    def test_requires_mismatch_reason_for_excluded_contrast(self):
        rows = self.assessed_rows(retry_value="no", eligible="no")
        errors, _ = validate_rows(rows)
        self.assertTrue(any("needs mismatch description" in e for e in errors), errors)
        for row in rows:
            row["capability_mismatch_description"] = "retry budgets differ by arm"
        errors, _ = validate_rows(rows)
        self.assertEqual(errors, [])

    def test_requires_reason_for_not_applicable_parity_dimension(self):
        rows = self.assessed_rows()
        rows[0]["same_baseline_api_observations"] = "n/a"
        rows[0]["nonapplicability_reason"] = ""
        errors, _ = validate_rows(rows)
        self.assertTrue(any("N/A parity fields need nonapplicability_reason" in e for e in errors), errors)
        rows[0]["nonapplicability_reason"] = "This workflow is UI-only for every arm."
        errors, _ = validate_rows(rows)
        self.assertEqual(errors, [])

    def test_covers_protocol_parity_dimensions(self):
        self.assertTrue({"same_inference_settings", "same_application_version",
                         "same_tool_api_privileges", "same_initial_environment_information",
                         "same_exploration_budget"} <= PARITY_FIELDS)

    def test_assessed_rows_require_traceable_evidence(self):
        rows = self.assessed_rows()
        rows[0]["evidence_reference"] = ""
        errors, _ = validate_rows(rows)
        self.assertTrue(any("needs evidence_reference" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
