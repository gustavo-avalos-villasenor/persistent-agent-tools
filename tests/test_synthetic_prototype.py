import json
import hashlib
import tempfile
import unittest
from pathlib import Path

from prototype.adapt_synthetic import (ContractError, FakeWebApp, Registry, execute,
                                      agent_generated_spec, run_agent_generated_demo,
                                      run_demo, supplied_spec)

ROOT = Path(__file__).resolve().parents[1]


class SyntheticLifecycleTests(unittest.TestCase):
    def test_contract_and_schema_drift_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = FakeWebApp()
            registry = Registry(Path(tmp) / "registry.json")
            registry.register(supplied_spec(app))
            before = app.snapshot()
            with self.assertRaises(ContractError):
                execute(registry, app, {"customer_id": "EXTRA", "status": "open", "unknown": "x"})
            self.assertEqual(app.snapshot(), before)
            self.assertEqual(execute(registry, app, {"customer_id": "A", "status": "open"})["customer_id"], "A")
            before = app.snapshot()
            app.schema_version = 2
            with self.assertRaisesRegex(ContractError, "schema drift"):
                execute(registry, app, {"account_id": "B", "status": "open"})
            self.assertEqual(app.snapshot(), before)
            active_before_invalid_candidate = registry.active()
            invalid_candidate = supplied_spec(app)
            invalid_candidate["expected_schema_version"] = 1
            with self.assertRaises(ContractError):
                registry.register(invalid_candidate, event="rejected_update", app=app)
            self.assertEqual(registry.active(), active_before_invalid_candidate)

    def test_persistence_update_rollback_and_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            result = run_demo(path)
            reopened = Registry(path)
            self.assertEqual(reopened.active()["version"], 1)
            self.assertEqual(result["active_after_update"], 2)
            self.assertEqual(result["rollback_active_version"], 1)
            self.assertIn("schema drift", result["stale_tool_after_registry_rollback"])
            self.assertTrue(result["registry_rollback_did_not_undo_application_state"])
            events = [row["event"] for row in json.loads(path.read_text())["audit"]]
            self.assertEqual(events, ["register", "controlled_update", "rollback"])

    def test_repeatability_of_recorded_run(self):
        results = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                results.append(run_demo(Path(tmp) / "registry.json"))
        self.assertEqual(results[0], results[1])

    def test_agent_authored_tool_handles_heldout_inputs_and_schema_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_agent_generated_demo(Path(tmp) / "generated-registry.json")
        self.assertEqual([row["customer_id"] for row in result["v1_results"]],
                         ["HELDOUT-C-101", "HELDOUT-C-202"])
        self.assertIn("payload keys", result["invalid_payload_result"])
        self.assertTrue(result["invalid_payload_had_no_side_effect"])
        self.assertIn("schema drift", result["stale_v1_result_after_schema_change"])
        self.assertTrue(result["schema_drift_had_no_side_effect"])
        self.assertEqual(result["v2_result_after_controlled_update"],
                         {"account_id": "HELDOUT-C-303", "status": "closed"})
        self.assertEqual([event["event"] for event in result["registry_audit"]],
                         ["agent_generated_v1_register", "agent_generated_v2_register"])
        tool_source = (ROOT / "prototype/agent_generated_tools.py").read_bytes()
        task_source = (ROOT / "prototype/agent_generated_task.json").read_bytes()
        self.assertEqual(result["tool_artifact_sha256"], hashlib.sha256(tool_source).hexdigest())
        self.assertEqual(result["task_brief_sha256"], hashlib.sha256(task_source).hexdigest())
        recorded = json.loads((ROOT / "prototype/agent_generated_run.json").read_text(encoding="utf-8"))
        self.assertEqual(result, recorded)
        self.assertIn("not an autonomous synthesis", result["interpretation"])

    def test_agent_generated_tool_rejects_unknown_schema_and_is_repeatable(self):
        results = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                results.append(run_agent_generated_demo(Path(tmp) / "generated-registry.json"))
        self.assertEqual(results[0], results[1])
        with self.assertRaisesRegex(ContractError, "no agent-authored tool artifact"):
            agent_generated_spec(FakeWebApp(schema_version=3))

    def test_unknown_generated_implementation_is_rejected_before_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = FakeWebApp()
            registry = Registry(Path(tmp) / "registry.json")
            valid = agent_generated_spec(app)
            registry.register(valid, app=app)
            active_before = registry.active()
            invalid = dict(valid, implementation_id="untrusted_dynamic_code")
            with self.assertRaisesRegex(ContractError, "unknown registered implementation"):
                registry.register(invalid, event="rejected_generated_candidate", app=app)
            self.assertEqual(registry.active(), active_before)


if __name__ == "__main__":
    unittest.main()
