import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from prototype.adapt_synthetic import ContractError, FakeWebApp
from prototype.deterministic_tool_pipeline import (
    CANDIDATE_PATHS,
    CASE_PATH,
    TASK_PATH,
    CandidateRegistry,
    FakeDocumentApp,
    evaluate_candidate,
    execute_candidate,
    load_json,
    run_pipeline,
    validate_candidate,
)


class DeterministicToolPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.task = load_json(TASK_PATH)
        cls.candidates = [load_json(path) for path in CANDIDATE_PATHS]
        cls.regression = load_json(CASE_PATH)

    def test_ai_proposed_candidates_pass_regression_and_negative_probes(self):
        for candidate in self.candidates:
            report = evaluate_candidate(
                candidate, self.regression[candidate["candidate_id"]], self.task["task_id"]
            )
            self.assertTrue(report["passed"], report["errors"])
            self.assertEqual(report["positive_passes"], 2)
            expected_negative_probes = (6 if candidate["operation"]["name"] == "create_batch"
                                        else (4 if candidate["operation"]["name"] == "submit_document" else 3))
            self.assertEqual(report["invalid_input_probes"], expected_negative_probes)
            self.assertEqual(report["invalid_input_no_side_effect_passes"], expected_negative_probes)
            self.assertTrue(report["stale_schema_rejected_without_write"])

    def test_batch_duplicate_inside_request_fails_without_partial_state(self):
        candidate = self.candidates[2]
        record = {"customer_id": "DUP-BATCH", "status": "active"}
        app = FakeWebApp(schema_version=1)
        before = app.snapshot()
        with self.assertRaisesRegex(ContractError, "duplicate"):
            execute_candidate(candidate, app, {"records": [record, dict(record)]},
                              self.task["task_id"])
        self.assertEqual(app.snapshot(), before)

    def test_batch_duplicate_with_existing_record_fails_without_partial_state(self):
        candidate = self.candidates[2]
        app = FakeWebApp(schema_version=1)
        app.create_record("customer_id", "EXISTING-BATCH", "open")
        before = app.snapshot()
        payload = {"records": [
            {"customer_id": "NEW-BATCH", "status": "pending"},
            {"customer_id": "EXISTING-BATCH", "status": "closed"},
        ]}
        with self.assertRaisesRegex(ContractError, "duplicate"):
            execute_candidate(candidate, app, payload, self.task["task_id"])
        self.assertEqual(app.snapshot(), before)

    def test_batch_unexpected_mid_write_failure_restores_prior_state(self):
        candidate = self.candidates[2]
        app = FakeWebApp(schema_version=1)
        app.create_record("customer_id", "PREEXISTING", "open")
        before = app.snapshot()
        original = app.create_record
        calls = 0

        def fail_on_second(identifier_key, identifier, status):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("injected second-write failure")
            return original(identifier_key, identifier, status)

        payload = {"records": [
            {"customer_id": "FIRST-NEW", "status": "pending"},
            {"customer_id": "SECOND-NEW", "status": "active"},
        ]}
        with patch.object(app, "create_record", side_effect=fail_on_second):
            with self.assertRaisesRegex(RuntimeError, "injected second-write"):
                execute_candidate(candidate, app, payload, self.task["task_id"])
        self.assertEqual(app.snapshot(), before)

    def test_document_candidate_is_bound_to_separate_document_application(self):
        candidate = self.candidates[4]
        with self.assertRaisesRegex(ContractError, "application does not match"):
            validate_candidate(candidate, FakeWebApp(schema_version=1), self.task["task_id"])
        app = FakeDocumentApp(schema_version=1)
        result = execute_candidate(candidate, app,
                                   {"document_id": "DOC-SUBMIT-01", "owner_customer_id": "C-001",
                                    "classification": "tax"},
                                   self.task["task_id"])
        self.assertEqual(result, {"document_id": "DOC-SUBMIT-01", "owner_customer_id": "C-001",
                                  "classification": "tax"})
        self.assertEqual(app.snapshot(), {"DOC-SUBMIT-01": result})

    def test_document_submission_rejects_unknown_owner_without_write(self):
        candidate = self.candidates[4]
        app = FakeDocumentApp(schema_version=1)
        before = app.snapshot()
        with self.assertRaisesRegex(ContractError, "owner does not exist"):
            execute_candidate(candidate, app,
                              {"document_id": "DOC-UNKNOWN-OWNER", "owner_customer_id": "C-404",
                               "classification": "tax"}, self.task["task_id"])
        self.assertEqual(app.snapshot(), before)

    def test_candidate_contract_rejects_executable_code_and_unknown_fields(self):
        candidate = dict(self.candidates[0], python_source="__import__('os').system('false')")
        with self.assertRaisesRegex(ContractError, "exactly the supported"):
            validate_candidate(candidate, FakeWebApp(), self.task["task_id"])

    def test_candidate_contract_rejects_unsupported_operation_binding(self):
        candidate = json.loads(json.dumps(self.candidates[0]))
        candidate["operation"]["bindings"]["identifier"] = "arbitrary_path"
        with self.assertRaisesRegex(ContractError, "outside the deterministic runtime allowlist"):
            validate_candidate(candidate, FakeWebApp(), self.task["task_id"])

    def test_evaluation_rejects_empty_regression_suite(self):
        report = evaluate_candidate(self.candidates[0], [], self.task["task_id"])
        self.assertFalse(report["passed"])
        self.assertIn("at least one regression case", report["errors"][0])

    def test_evaluation_rejects_unsupported_schema_version(self):
        candidate = json.loads(json.dumps(self.candidates[0]))
        candidate["app_schema"]["version"] = 3
        report = evaluate_candidate(candidate, self.regression[candidate["candidate_id"]],
                                    self.task["task_id"])
        self.assertFalse(report["passed"])
        self.assertIn("unsupported application schema", report["errors"][0])

    def test_schema_mismatch_is_rejected_before_any_application_write(self):
        candidate = self.candidates[0]
        app = FakeWebApp(schema_version=1)
        app.schema_version = 2
        before = app.snapshot()
        with self.assertRaisesRegex(ContractError, "does not match"):
            execute_candidate(candidate, app, {"customer_id": "ID-X", "status": "open"},
                              self.task["task_id"])
        self.assertEqual(app.snapshot(), before)

    def test_invalid_payload_shapes_fail_without_side_effects(self):
        candidate = self.candidates[0]
        payloads = [
            {"customer_id": "ID-X", "status": "open", "extra": "x"},
            {"customer_id": "ID-X"},
            {"customer_id": "", "status": "open"},
            {"customer_id": "ID-X", "status": 5},
        ]
        for payload in payloads:
            app = FakeWebApp(schema_version=1)
            before = app.snapshot()
            with self.subTest(payload=payload), self.assertRaises(ContractError):
                execute_candidate(candidate, app, payload, self.task["task_id"])
            self.assertEqual(app.snapshot(), before)

    def test_registry_refuses_candidate_without_matching_passing_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            registry = CandidateRegistry(Path(temp) / "registry.json")
            candidate = json.loads(json.dumps(self.candidates[0]))
            candidate["operation"]["bindings"]["identifier"] = "arbitrary_path"
            cases = self.regression[candidate["candidate_id"]]
            with self.assertRaisesRegex(ContractError, "without passing validation"):
                registry.promote(candidate, cases, self.task["task_id"])
            state = json.loads((Path(temp) / "registry.json").read_text())
            self.assertEqual(state["candidates"], [])
            self.assertIsNone(state["active_candidate_id"])

    def test_registry_records_candidate_hash_and_validation_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            registry_path = Path(temp) / "registry.json"
            registry = CandidateRegistry(registry_path)
            candidate = self.candidates[0]
            report = registry.promote(candidate, self.regression[candidate["candidate_id"]],
                                      self.task["task_id"])
            state = json.loads(registry_path.read_text())
            self.assertEqual(state["active_candidate_id"], candidate["candidate_id"])
            self.assertEqual(state["candidates"][0]["validation"], report)
            self.assertEqual(report["candidate_sha256"], state["candidates"][0]["sha256"])
            self.assertEqual(state["audit"][0]["event"], "promote_after_validation")

    def test_pipeline_is_repeatable_and_promotes_only_validated_v1_and_v2(self):
        results = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as temp:
                results.append(run_pipeline(Path(temp) / "registry.json"))
        self.assertEqual(results[0], results[1])
        report = results[0]
        self.assertEqual(report["active_candidate_id"], "docs-submit-v2")
        self.assertEqual([item["positive_passes"] for item in report["candidate_reports"]], [2] * 6)
        self.assertIn("two synthetic applications", report["interpretation"])
        self.assertIn("no runtime LLM/API call", report["builder"])
        recorded = json.loads((Path(__file__).resolve().parents[1]
                               / "prototype" / "deterministic_tool_run.json").read_text())
        self.assertEqual(report, recorded)


if __name__ == "__main__":
    unittest.main()
