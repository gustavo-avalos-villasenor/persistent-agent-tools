import json
import csv
import copy
import unittest
from pathlib import Path

from prototype.pilot_environment import PilotEnvironment, SafeFailure, oracle, validate_execution_trace
from research.pilot.verify_reset_isolation import run_audit

ROOT = Path(__file__).resolve().parents[1] / "research" / "pilot"
TASKS = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]


class PilotEnvironmentTests(unittest.TestCase):
    @staticmethod
    def rename_result_key(value, old, new):
        if isinstance(value, dict):
            return {new if key == old else key: PilotEnvironmentTests.rename_result_key(item, old, new)
                    for key, item in value.items()}
        if isinstance(value, list):
            return [PilotEnvironmentTests.rename_result_key(item, old, new) for item in value]
        return value

    def test_applicable_mutation_smoke_matrix(self):
        with (ROOT / "mutation_applicability.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        applicable = [r for r in rows if r["applicable_channel"] != "not applicable"]
        self.assertEqual(len(applicable), 82)
        for row in applicable:
            workflow_id = row["workflow_id"]
            spec = TASKS[workflow_id]
            channel = row["applicable_channel"]
            if channel == "ui and api":
                channel = spec["channel"]
            with self.subTest(workflow=workflow_id, mutation=row["mutation_class"]):
                env = PilotEnvironment(spec["app"])
                before = env.snapshot()["state"]
                env.mutate(row["mutation_class"], "nonbreaking")
                actual = env.run(workflow_id, spec["payload"], channel=channel)
                expected = spec["expected_result"]
                if row["mutation_class"] == "field_rename" and channel == "api":
                    old = {"crm_synth": "customer_id", "docs_synth": "document_id",
                           "inventory_synth": "sku"}[spec["app"]]
                    new = {"crm_synth": "account_id", "docs_synth": "file_id",
                           "inventory_synth": "item_sku"}[spec["app"]]
                    expected = self.rename_result_key(expected, old, new)
                result = oracle(before, env.snapshot()["state"], actual, expected,
                                spec["changed_prefixes"], spec["expected_after_state_sha256"])
                self.assertTrue(result["success"], result)
                self.assertEqual([event["event_type"] for event in env.execution_trace],
                                 ["mutation", "operation"])
                self.assertEqual(env.execution_trace[0]["mutation"], row["mutation_class"])
                self.assertEqual(env.execution_trace[0]["change_kind"], "nonbreaking")
                self.assertEqual(env.execution_trace[0]["before_state_sha256"],
                                 env.execution_trace[0]["after_state_sha256"])
                self.assertNotEqual(env.execution_trace[0]["before_environment_sha256"],
                                    env.execution_trace[0]["after_environment_sha256"])
                env = PilotEnvironment(spec["app"])
                before = env.state_hash()
                env.mutate(row["mutation_class"], "breaking")
                with self.assertRaises(SafeFailure):
                    env.run(workflow_id, spec["payload"], channel=channel)
                self.assertEqual(env.state_hash(), before)
                self.assertEqual([event["event_type"] for event in env.execution_trace],
                                 ["mutation", "operation"])
                self.assertEqual(env.execution_trace[0]["change_kind"], "breaking")
                self.assertEqual(env.execution_trace[0]["before_state_sha256"],
                                 env.execution_trace[0]["after_state_sha256"])
                self.assertNotEqual(env.execution_trace[0]["before_environment_sha256"],
                                    env.execution_trace[0]["after_environment_sha256"])
                self.assertEqual(env.execution_trace[1]["outcome"], "failed")

    def test_operation_oracles_after_contract_migration(self):
        with (ROOT / "mutation_applicability.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        contract_mutations = {"dom_structure", "css_selector", "api_schema", "field_rename"}
        cases = [r for r in rows if r["applicable_channel"] != "not applicable"
                 and r["mutation_class"] in contract_mutations]
        self.assertEqual(len(cases), 44)
        old_fields = {"crm_synth": "customer_id", "docs_synth": "document_id", "inventory_synth": "sku"}
        for row in cases:
            wid = row["workflow_id"]
            spec = TASKS[wid]
            mutation = row["mutation_class"]
            channel = row["applicable_channel"]
            if channel == "ui and api":
                channel = spec["channel"]
            with self.subTest(workflow=wid, mutation=mutation):
                env = PilotEnvironment(spec["app"])
                before = env.snapshot()["state"]
                env.mutate(mutation, "breaking")
                contract = {"ui_version": env.env["ui_version"],
                            "css_version": env.env["css_version"],
                            "api_version": env.env["api_version"],
                            "id_field": env.env["id_field"]}
                payload = spec["payload"]
                expected = spec["expected_result"]
                if mutation == "field_rename":
                    old = old_fields[spec["app"]]
                    new = env.env["id_field"]
                    payload = self.rename_result_key(payload, old, new)
                    expected = self.rename_result_key(expected, old, new)
                if mutation == "api_schema":
                    expected = {"schema_version": 2, "data": expected}
                actual = env.run(wid, payload, channel=channel, contract=contract)
                adjudication = oracle(before, env.snapshot()["state"], actual, expected,
                                     spec["changed_prefixes"], spec["expected_after_state_sha256"])
                self.assertTrue(adjudication["success"], adjudication)

    def test_all_twelve_baseline_tasks_and_oracles(self):
        self.assertEqual(len(TASKS), 12)
        for workflow_id, spec in TASKS.items():
            with self.subTest(workflow=workflow_id):
                env = PilotEnvironment(spec["app"])
                fixture_hash = env.reset()
                before = env.snapshot()["state"]
                result = env.run(workflow_id, spec["payload"], channel=spec["channel"])
                after = env.snapshot()["state"]
                adjudication = oracle(before, after, result, spec["expected_result"], spec["changed_prefixes"],
                                      spec["expected_after_state_sha256"])
                self.assertTrue(adjudication["success"], adjudication)
                final_hash = env.state_hash()
                self.assertEqual(env.reset(), fixture_hash)
                replay = env.run(workflow_id, spec["payload"], channel=spec["channel"])
                self.assertEqual(replay, result)
                self.assertEqual(env.state_hash(), final_hash)
                tail = env.execution_trace[-3:]
                self.assertEqual([event["event_type"] for event in tail],
                                 ["operation", "reset", "operation"])
                self.assertEqual(tail[1]["before_state_sha256"], final_hash)
                self.assertEqual(tail[1]["after_state_sha256"], fixture_hash)

    def test_independent_fixture_comparator_reset_and_cross_app_isolation(self):
        result = run_audit()
        self.assertEqual(result["result"], "pass")
        self.assertEqual(result["apps_checked"], 3)
        self.assertEqual(result["cross_app_write_isolation_checks"], 6)
        self.assertEqual(result["fixture_reset_checks"], 3)
        self.assertEqual(result["complete_environment_reset_checks"], 3)

    def test_oracle_rejects_unexpected_side_effect(self):
        before = {"records": {}}
        after = {"records": {"expected": {"status": "open"}, "extra": {"status": "open"}}}
        expected = {"records": {"expected": {"status": "open"}}}
        result = oracle(before, after, {"ok": True}, {"ok": True}, ["$.records.expected"],
                        PilotEnvironment._hash(expected))
        self.assertFalse(result["success"])

    def test_oracle_does_not_accept_sibling_path_prefix_collision(self):
        before = {"customers": {}}
        after = {"customers": {"C-002-extra": {"status": "active"}}}
        result = oracle(before, after, {"ok": True}, {"ok": True}, ["$.customers.C-002"],
                        PilotEnvironment._hash({"customers": {"C-002": {"status": "active"}}}))
        self.assertFalse(result["success"])

    def test_oracle_rejects_missing_expected_write_even_when_result_matches(self):
        before = {"records": {}}
        expected_after = {"records": {"R-1": {"status": "open"}}}
        result = oracle(before, before, {"created": "R-1"}, {"created": "R-1"}, ["$.records.R-1"],
                        PilotEnvironment._hash(expected_after))
        self.assertFalse(result["success"])
        self.assertFalse(result["expected_paths_present"])

    def test_oracle_rejects_wrong_persisted_value_inside_allowed_path(self):
        before = {"records": {"R-1": {"status": "open"}}}
        expected_after = {"records": {"R-1": {"status": "closed"}}}
        actual_after = {"records": {"R-1": {"status": "stale"}}}
        result = oracle(before, actual_after, {"status": "closed"}, {"status": "closed"},
                        ["$.records.R-1.status"], PilotEnvironment._hash(expected_after))
        self.assertFalse(result["success"])
        self.assertFalse(result["exact_state_match"])

    def test_stale_inventory_write_fails_closed_and_oracle_rejects_drifted_task_state(self):
        spec = TASKS["INV-02"]
        env = PilotEnvironment("inventory_synth")
        # Simulate another actor updating the item before this task is applied.
        env.state["items"]["SKU-001"]["quantity"] = 11
        env.state["items"]["SKU-001"]["version"] = 2
        before = copy.deepcopy(env.state)
        with self.assertRaisesRegex(SafeFailure, "stale expected version"):
            env.run("INV-02", spec["payload"], channel="ui")
        self.assertEqual(env.state, before)
        self.assertEqual(len(env.execution_trace), 1)
        event = env.execution_trace[0]
        self.assertEqual(event["outcome"], "failed")
        self.assertEqual(event["error"], "stale expected version")
        self.assertEqual(event["before_state_sha256"], event["after_state_sha256"])
        self.assertEqual(event["changed_paths"], [])
        result = oracle(before, env.state, None, spec["expected_result"], spec["changed_prefixes"],
                        spec["expected_after_state_sha256"], error="stale expected version")
        self.assertFalse(result["success"])
        self.assertFalse(result["exact_state_match"])

    def test_trace_validator_rejects_missing_reordered_duplicate_and_broken_chain_events(self):
        env = PilotEnvironment("crm_synth")
        env.mutate("dom_structure", "breaking")
        env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api")
        env.inject_reset_probe_state()
        env.reset()
        self.assertEqual([event["event_type"] for event in env.execution_trace],
                         ["mutation", "operation", "reset_probe", "reset"])
        self.assertEqual(validate_execution_trace(env.execution_trace), [])

        missing = copy.deepcopy(env.execution_trace)
        del missing[1]
        errors = validate_execution_trace(missing)
        self.assertTrue(any("sequence is missing" in error for error in errors), errors)
        self.assertTrue(any("hash chain is discontinuous" in error for error in errors), errors)

        reordered = copy.deepcopy(env.execution_trace)
        reordered[0], reordered[1] = reordered[1], reordered[0]
        errors = validate_execution_trace(reordered)
        self.assertTrue(any("out of order" in error for error in errors), errors)

        duplicated = copy.deepcopy(env.execution_trace)
        duplicated.insert(1, copy.deepcopy(duplicated[0]))
        errors = validate_execution_trace(duplicated)
        self.assertTrue(any("duplicated" in error for error in errors), errors)

        broken = copy.deepcopy(env.execution_trace)
        broken[0]["after_environment_sha256"] = "0" * 64
        errors = validate_execution_trace(broken)
        self.assertTrue(any("environment hash chain is discontinuous" in error for error in errors), errors)

    def test_ui_and_api_contract_changes_fail_closed(self):
        payload = TASKS["CRM-01"]["payload"]
        for mutation, channel, contract_kwargs in [
            ("dom_structure", "ui", {"ui_version": 1}),
            ("css_selector", "ui", {"css_version": 1}),
            ("api_schema", "api", {"api_version": 1}),
            ("field_rename", "api", {"api_version": 1}),
        ]:
            with self.subTest(mutation=mutation):
                env = PilotEnvironment("crm_synth")
                before = env.state_hash()
                env.mutate(mutation, "breaking")
                contract = {"ui_version": 1, "css_version": 1, "api_version": 1, "id_field": "customer_id"}
                contract.update(contract_kwargs)
                with self.assertRaises(SafeFailure):
                    env.run("CRM-01", payload, channel=channel, contract=contract)
                self.assertEqual(env.state_hash(), before)

    def test_compatible_changes_keep_old_contract_and_breaking_changes_need_new_one(self):
        env = PilotEnvironment("crm_synth")
        env.mutate("api_schema", "nonbreaking")
        old = {"ui_version": 1, "css_version": 1, "api_version": 1, "id_field": "customer_id"}
        result = env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api", contract=old)
        self.assertEqual(result["created"]["customer_id"], "C-002")
        env = PilotEnvironment("crm_synth")
        env.mutate("field_rename", "nonbreaking")
        result = env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api", contract=old)
        self.assertEqual(result["created"]["account_id"], "C-002")
        env = PilotEnvironment("crm_synth")
        env.mutate("field_rename", "breaking")
        current = {"ui_version": 1, "css_version": 1, "api_version": 2, "id_field": "account_id"}
        payload = {**TASKS["CRM-01"]["payload"], "account_id": "C-002"}
        payload.pop("customer_id")
        result = env.run("CRM-01", payload, channel="api", contract=current)
        self.assertEqual(result["created"]["account_id"], "C-002")

    def test_api_schema_envelope_requires_and_uses_v2_contract(self):
        env = PilotEnvironment("crm_synth")
        env.mutate("api_schema", "nonbreaking")
        old = {"ui_version": 1, "css_version": 1, "api_version": 1, "id_field": "customer_id"}
        legacy = env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api", contract=old)
        self.assertIn("created", legacy)
        current = {**old, "api_version": 2}
        env = PilotEnvironment("crm_synth")
        env.mutate("api_schema", "nonbreaking")
        payload = {**TASKS["CRM-01"]["payload"], "customer_id": "C-004"}
        versioned = env.run("CRM-01", payload, channel="api", contract=current)
        self.assertEqual(versioned["schema_version"], 2)
        self.assertIn("data", versioned)
        env = PilotEnvironment("crm_synth")
        env.mutate("api_schema", "breaking")
        with self.assertRaises(SafeFailure):
            env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api", contract=old)
        current_result = env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="api", contract=current)
        self.assertEqual(current_result["schema_version"], 2)

    def test_retry_auth_validation_and_rate_limit_boundaries(self):
        env = PilotEnvironment("crm_synth")
        env.mutate("transient_service_failure", "nonbreaking")
        env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="ui", retries=2)
        env = PilotEnvironment("crm_synth")
        env.mutate("transient_service_failure", "breaking")
        before = env.state_hash()
        with self.assertRaises(SafeFailure):
            env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="ui", retries=2)
        self.assertEqual(env.state_hash(), before)
        env = PilotEnvironment("crm_synth")
        env.mutate("authentication_flow", "breaking")
        with self.assertRaisesRegex(SafeFailure, "authentication"):
            env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="ui")
        env.env["session_epoch"] = env.env["auth_epoch"]
        env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="ui")
        env = PilotEnvironment("crm_synth")
        env.mutate("validation_rule", "breaking")
        with self.assertRaisesRegex(SafeFailure, "invalid status"):
            env.run("CRM-01", TASKS["CRM-01"]["payload"], channel="ui")
        env = PilotEnvironment("crm_synth")
        env.mutate("rate_limit", "breaking")
        before = env.state_hash()
        with self.assertRaisesRegex(SafeFailure, "rate limit"):
            env.run("CRM-04", TASKS["CRM-04"]["payload"], channel="api")
        self.assertEqual(env.state_hash(), before)

    def test_idempotency_prevents_duplicate_after_lost_commit_response(self):
        env = PilotEnvironment("crm_synth")
        env.env["lose_response_after_commit"] = True
        payload = TASKS["CRM-01"]["payload"]
        with self.assertRaisesRegex(SafeFailure, "response lost after commit"):
            env.run("CRM-01", payload, channel="ui", idempotency_key="attempt-001")
        committed_hash = env.state_hash()
        self.assertIn("C-002", env.state["customers"])
        result = env.run("CRM-01", payload, channel="ui", idempotency_key="attempt-001")
        self.assertEqual(result, TASKS["CRM-01"]["expected_result"])
        self.assertEqual(env.state_hash(), committed_hash)
        changed_payload = {**payload, "name": "Different request"}
        with self.assertRaisesRegex(SafeFailure, "different request"):
            env.run("CRM-01", changed_payload, channel="ui", idempotency_key="attempt-001")
        self.assertEqual(env.state_hash(), committed_hash)
        self.assertEqual([event["outcome"] for event in env.execution_trace],
                         ["failed", "succeeded", "failed"])
        self.assertTrue(env.execution_trace[0]["state_changed"])
        self.assertFalse(env.execution_trace[0]["idempotency_replay"])
        self.assertTrue(env.execution_trace[1]["same_request_as_prior"])
        self.assertTrue(env.execution_trace[1]["idempotency_replay"])
        self.assertFalse(env.execution_trace[1]["state_changed"])
        self.assertFalse(env.execution_trace[2]["idempotency_replay"])

        duplicate_env = PilotEnvironment("crm_synth")
        duplicate_env.run("CRM-01", payload, channel="ui")
        with self.assertRaisesRegex(SafeFailure, "duplicate customer"):
            duplicate_env.run("CRM-01", payload, channel="ui")
        duplicate_event = duplicate_env.execution_trace[1]
        self.assertTrue(duplicate_event["same_request_as_prior"])
        self.assertFalse(duplicate_event["idempotency_replay"])
        self.assertFalse(duplicate_event["state_changed"])

    def test_document_update_validates_payload_and_normalizes_classification(self):
        env = PilotEnvironment("docs_synth")
        before = env.snapshot()
        with self.assertRaises(SafeFailure) as missing:
            env.run("DOC-02", {"document_id": "D-001"}, channel="ui")
        self.assertEqual(missing.exception.code, "invalid_payload")
        self.assertEqual(env.snapshot()["state"], before["state"])
        with self.assertRaises(SafeFailure) as extra:
            env.run("DOC-02", {"document_id": "D-001", "classification": "tax",
                                "unexpected": True}, channel="ui")
        self.assertEqual(extra.exception.code, "invalid_payload")
        self.assertEqual(env.snapshot()["state"], before["state"])
        result = env.run("DOC-02", {"document_id": "D-001",
                                     "classification": "  TAX  "}, channel="ui")
        self.assertEqual(result["updated"]["classification"], "tax")
        self.assertEqual(result["updated"]["audit_seq"], 2)

    def test_inventory_link_is_idempotent_and_rejects_conflict_without_write(self):
        env = PilotEnvironment("inventory_synth")
        env.run("INV-01", {"sku": "SKU-002", "name": "Synthetic Cable",
                           "quantity": 1}, channel="ui")
        payload = {"order_id": "O-001", "sku": "SKU-001"}
        first = env.run("INV-03", payload, channel="ui")
        state_after_first = env.snapshot()["state"]
        second = env.run("INV-03", payload, channel="ui")
        self.assertEqual(first, second)
        self.assertEqual(env.snapshot()["state"], state_after_first)
        before_conflict = env.snapshot()["state"]
        with self.assertRaises(SafeFailure) as conflict:
            env.run("INV-03", {"order_id": "O-001", "sku": "SKU-002"}, channel="ui")
        self.assertEqual(conflict.exception.code, "link_conflict")
        self.assertEqual(env.snapshot()["state"], before_conflict)

    def test_all_workflows_reject_unknown_top_level_fields_without_writes(self):
        for workflow_id, spec in TASKS.items():
            with self.subTest(workflow=workflow_id):
                env = PilotEnvironment(spec["app"])
                payload = {**spec["payload"], "unexpected_contract_field": True}
                before = env.snapshot()["state"]
                with self.assertRaises(SafeFailure) as rejected:
                    env.run(workflow_id, payload, channel=spec["channel"])
                self.assertEqual(rejected.exception.code, "invalid_payload")
                self.assertEqual(env.snapshot()["state"], before)

    def test_document_foreign_keys_are_not_trimmed_as_free_text(self):
        docs = PilotEnvironment("docs_synth")
        before_docs = docs.snapshot()["state"]
        with self.assertRaises(SafeFailure) as submit:
            docs.run("DOC-01", {"document_id": "D-002", "owner_customer_id": " C-001 ",
                                 "classification": "tax"}, channel="ui")
        self.assertEqual(submit.exception.code, "not_found")
        self.assertEqual(docs.snapshot()["state"], before_docs)

        with self.assertRaises(SafeFailure) as link:
            docs.run("DOC-03", {"document_id": "D-001", "customer_id": " C-001 "},
                     channel="ui")
        self.assertEqual(link.exception.code, "not_found")
        self.assertEqual(docs.snapshot()["state"], before_docs)


if __name__ == "__main__":
    unittest.main()
