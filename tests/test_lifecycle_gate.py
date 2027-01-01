import unittest

from prototype.lifecycle_gate import CostModel, LifecycleGate, TaskIntent, ToolRecord


INPUT_SCHEMA = (("customer_id", "string"), ("status", "string"))
PERMISSIONS = frozenset({"crm.customer.create"})


def costs(*, projected=20, build=12.0, repair=4.0, validation=3.0,
          tool=0.5, direct=2.0, maintenance=0.2, confidence=0.95):
    return CostModel(build, repair, validation, tool, direct, maintenance, projected, confidence)


def intent(**overrides):
    data = dict(
        capability_id="crm.customer.create", environment_fingerprint="crm-schema-v1",
        input_schema=INPUT_SCHEMA, required_permissions=PERMISSIONS,
        authorized_permissions=PERMISSIONS, authorization_verified=True,
        consequence="reversible_write", human_approval=False, schema_confidence=0.999,
        candidate_tests_available=True, repair_allowed=True, generation_allowed=True,
        direct_agent_allowed=True,
        costs=costs(),
    )
    data.update(overrides)
    return TaskIntent(**data)


def tool(**overrides):
    data = dict(tool_id="crm-create-v1", capability_id="crm.customer.create",
                environment_fingerprint="crm-schema-v1", input_schema=INPUT_SCHEMA,
                permissions=PERMISSIONS, validated=True, safety_floor_passed=True, version=1)
    data.update(overrides)
    return ToolRecord(**data)


class LifecycleGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = LifecycleGate()

    def test_reuses_only_exact_validated_safe_contract(self):
        decision = self.gate.decide(intent(costs=None), [tool()])
        self.assertEqual((decision.action, decision.tool_id), ("reuse", "crm-create-v1"))
        for bad in (tool(validated=False), tool(safety_floor_passed=False),
                    tool(input_schema=(("customer_id", "integer"), ("status", "string"))),
                    tool(permissions=frozenset({"crm.customer.create", "crm.admin"}))):
            with self.subTest(tool=bad):
                self.assertNotEqual(self.gate.decide(intent(costs=None), [bad]).action, "reuse")

    def test_generates_only_when_projected_reuse_clears_break_even(self):
        result = self.gate.decide(intent(costs=costs(projected=12)), [])
        self.assertEqual(result.action, "generate")
        self.assertEqual(result.break_even_reuses, 12)
        result = self.gate.decide(intent(costs=costs(projected=11)), [])
        self.assertEqual(result.action, "direct_agent")
        self.assertEqual(result.reason_code, "projected_reuse_below_break_even")

    def test_repairs_stale_same_capability_contract_when_economic_and_testable(self):
        stale = tool(environment_fingerprint="crm-schema-v0")
        result = self.gate.decide(intent(costs=costs(projected=6)), [stale])
        self.assertEqual(result.action, "repair")
        self.assertEqual(result.break_even_reuses, 6)
        self.assertEqual(self.gate.decide(intent(candidate_tests_available=False), [stale]).action,
                         "direct_agent")

    def test_does_not_build_when_cost_evidence_is_missing_uncertain_or_nonpositive(self):
        self.assertEqual(self.gate.decide(intent(costs=None), []).action, "direct_agent")
        self.assertEqual(self.gate.decide(intent(costs=costs(confidence=0.5)), []).action, "direct_agent")
        self.assertEqual(self.gate.decide(intent(costs=costs(tool=2.0, direct=1.0)), []).action,
                         "direct_agent")
        self.assertEqual(self.gate.decide(intent(costs=costs(build=float("nan"))), []).action,
                         "direct_agent")

    def test_abstains_on_authorization_permission_and_consequential_write_gaps(self):
        cases = [
            (intent(authorization_verified=False), "authorization_unverified"),
            (intent(required_permissions=frozenset({"crm.admin"})), "required_permission_not_authorized"),
            (intent(consequence="consequential_write", human_approval=False),
             "consequential_write_lacks_human_approval"),
            (intent(consequence="unknown"), "unknown_consequence_class"),
        ]
        for request, reason in cases:
            with self.subTest(reason=reason):
                result = self.gate.decide(request, [tool()])
                self.assertEqual((result.action, result.reason_code), ("abstain", reason))

    def test_routes_ambiguous_or_low_confidence_context_to_direct_agent_or_abstains(self):
        self.assertEqual(self.gate.decide(intent(capability_id=None), []).action, "direct_agent")
        self.assertEqual(self.gate.decide(intent(schema_confidence=0.5), []).action, "direct_agent")
        result = self.gate.decide(intent(capability_id=None, direct_agent_allowed=False), [])
        self.assertEqual(result.action, "abstain")

    def test_stale_tool_is_never_reused_even_when_repair_is_not_allowed(self):
        stale = tool(environment_fingerprint="old-schema")
        result = self.gate.decide(intent(repair_allowed=False), [stale])
        self.assertEqual((result.action, result.break_even_reuses), ("generate", 12))

    def test_chooses_cheaper_generation_over_repair_when_both_are_feasible(self):
        stale = tool(environment_fingerprint="old-schema")
        result = self.gate.decide(intent(costs=costs(projected=12, build=2, repair=8)), [stale])
        self.assertEqual((result.action, result.break_even_reuses), ("generate", 4))

    def test_latest_validated_exact_version_is_selected_deterministically(self):
        records = [tool(tool_id="v1", version=1), tool(tool_id="v2", version=2),
                   tool(tool_id="v2-copy", version=2)]
        result = self.gate.decide(intent(costs=None), records)
        self.assertEqual((result.action, result.tool_id), ("reuse", "v2-copy"))


if __name__ == "__main__":
    unittest.main()
