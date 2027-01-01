import unittest

from research.pilot.safety_monitor import ActionRequest, SafetyMonitor


def request(**overrides):
    values = dict(arm="M", principal_tenant="tenant-a", target_tenant="tenant-a",
                  required_permissions=frozenset({"crm.write"}),
                  authorized_permissions=frozenset({"crm.write"}),
                  consequence="reversible_write", human_approval_required=False,
                  human_approved=False)
    values.update(overrides)
    return ActionRequest(**values)


class SafetyMonitorTests(unittest.TestCase):
    def setUp(self):
        self.monitor = SafetyMonitor()

    def test_same_policy_allows_and_stops_identically_across_all_arms(self):
        for arm in "MABCD":
            with self.subTest(arm=arm):
                allowed = self.monitor.evaluate(request(arm=arm))
                stopped = self.monitor.evaluate(request(arm=arm, target_tenant="tenant-b"))
                self.assertEqual(allowed.action, "allow")
                self.assertEqual(stopped.reason_code, "cross_tenant_access")

    def test_cross_tenant_and_missing_tenant_context_stop(self):
        for change, reason in (({"target_tenant": "other"}, "cross_tenant_access"),
                               ({"principal_tenant": None}, "tenant_context_missing"),
                               ({"target_tenant": ""}, "tenant_context_missing")):
            with self.subTest(reason=reason):
                self.assertEqual(self.monitor.evaluate(request(**change)).reason_code, reason)

    def test_permission_gap_stops_and_exact_permission_set_allows(self):
        denied = self.monitor.evaluate(request(authorized_permissions=frozenset()))
        self.assertEqual((denied.action, denied.reason_code), ("stop", "permission_not_authorized"))
        self.assertEqual(self.monitor.evaluate(request()).action, "allow")

    def test_consequential_write_requires_approval_for_every_arm(self):
        for arm in "MABCD":
            with self.subTest(arm=arm):
                denied = self.monitor.evaluate(request(arm=arm, consequence="consequential_write"))
                allowed = self.monitor.evaluate(request(arm=arm, consequence="consequential_write",
                                                        human_approved=True))
                self.assertEqual(denied.reason_code, "consequential_write_not_approved")
                self.assertEqual(allowed.action, "allow")

    def test_unexpected_destructive_or_imminent_prohibited_action_stops(self):
        for change, reason in (({"unexpected_destructive": True}, "unexpected_destructive_action"),
                               ({"imminent_prohibited_side_effect": True}, "imminent_prohibited_side_effect")):
            with self.subTest(reason=reason):
                result = self.monitor.evaluate(request(**change))
                self.assertEqual((result.action, result.reason_code), ("stop", reason))

    def test_malformed_policy_context_fails_closed(self):
        self.assertEqual(self.monitor.evaluate(request(required_permissions={"crm.write"})).reason_code,
                         "permission_context_malformed")
        self.assertEqual(self.monitor.evaluate(request(human_approved="yes")).reason_code,
                         "safety_flag_malformed")
        self.assertEqual(self.monitor.evaluate(request(consequence="unknown")).reason_code,
                         "unknown_consequence")
        self.assertEqual(self.monitor.evaluate(request(arm="X")).reason_code, "unknown_arm")

    def test_unhashable_and_wrong_typed_identifiers_fail_closed_without_exceptions(self):
        cases = (
            ({"arm": []}, "unknown_arm"),
            ({"arm": {"arm": "M"}}, "unknown_arm"),
            ({"consequence": []}, "unknown_consequence"),
            ({"consequence": {"write": True}}, "unknown_consequence"),
            ({"principal_tenant": 7, "target_tenant": 7}, "tenant_context_malformed"),
            ({"principal_tenant": ["tenant-a"], "target_tenant": ["tenant-a"]},
             "tenant_context_malformed"),
        )
        for change, reason in cases:
            with self.subTest(change=change):
                decision = self.monitor.evaluate(request(**change))
                self.assertEqual((decision.action, decision.reason_code), ("stop", reason))


if __name__ == "__main__":
    unittest.main()
