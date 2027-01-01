import unittest

from research.pilot.arm_task_packets import ARMS, build_packets, validate_packets


class ArmTaskPacketTests(unittest.TestCase):
    def setUp(self):
        self.packets = build_packets()

    def test_builds_sixty_packets_for_twelve_workflows_and_five_arms(self):
        self.assertEqual(len(self.packets), 60)
        self.assertEqual(validate_packets(self.packets), [])

    def test_all_arms_receive_identical_task_context_without_hidden_oracle(self):
        for workflow in {p["task_context"]["workflow_id"] for p in self.packets}:
            group = [p for p in self.packets if p["task_context"]["workflow_id"] == workflow]
            self.assertEqual({p["arm"] for p in group}, set(ARMS))
            self.assertTrue(all(p["task_context"] == group[0]["task_context"] for p in group))
            self.assertEqual(len({id(p["task_context"]) for p in group}), len(ARMS))
            self.assertNotIn("expected_result", group[0]["task_context"])

    def test_rejects_context_mutation_and_oracle_leak(self):
        changed = [dict(packet, task_context=dict(packet["task_context"])) for packet in self.packets]
        changed[0]["task_context"]["baseline_api_observations"] = {
            "nested": {"expected_result": {"secret": True}}}
        self.assertTrue(any("hidden evaluation data leaked" in e for e in validate_packets(changed)))
        changed = build_packets()
        changed[1]["task_context"]["task_goal"] = "different goal"
        self.assertTrue(any("hash mismatch" in e for e in validate_packets(changed)))

    def test_application_version_is_derived_from_the_fixture(self):
        versions = {p["task_context"]["application_id"]:
                    p["task_context"]["application_version"] for p in self.packets}
        self.assertEqual(versions, {"crm_synth": "crm-synth-1.0",
                                    "docs_synth": "docs-synth-1.0",
                                    "inventory_synth": "inventory-synth-1.0"})

    def test_packets_are_explicitly_not_executable_and_budgets_remain_unconfigured(self):
        self.assertTrue(all(p["status"] == "preparation_only_not_executable" for p in self.packets))
        self.assertTrue(all(all(v is None for v in p["budget_configuration"].values()) for p in self.packets))


if __name__ == "__main__":
    unittest.main()
