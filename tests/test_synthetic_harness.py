import unittest
import json
import copy
from dataclasses import replace
from pathlib import Path

from research.pilot.arm_task_packets import build_packets, sha256
from prototype.pilot_environment import PilotEnvironment
from research.pilot.safety_monitor import SafetyDecision, SafetyMonitor
from research.pilot.synthetic_harness import (
    ROOT, SMOKE_PROFILE, DirectReplayTestDouble, _InProcessBackend,
    reconcile_engineering_log, run_engineering_smoke, run_matrix_smoke,
    to_engineering_attempt_rows,
)


class StopAll:
    def evaluate(self, request):
        return SafetyDecision("stop", "test_stop")


class TriggerPolicyStop:
    def __init__(self, **overrides):
        self.overrides = overrides

    def evaluate(self, request):
        return SafetyMonitor().evaluate(replace(request, **self.overrides))


class BadAdapter:
    adapter_id = "bad"
    provenance = "real_arm"


class SyntheticHarnessTests(unittest.TestCase):
    def test_pipeline_smokes_all_sixty_contexts_without_arm_claims(self):
        reports = run_matrix_smoke()
        self.assertEqual(len(reports), 60)
        self.assertTrue(all(report["success"] for report in reports))
        self.assertTrue(all(report["claim_eligible_as_arm_result"] is False for report in reports))
        self.assertEqual({report["adapter_id"] for report in reports}, {"direct-replay-test-double"})
        self.assertEqual({report["smoke_profile"] for report in reports}, {"local-pipeline-smoke-v1"})
        self.assertTrue(all(report["study_budget_claim"] is False for report in reports))
        self.assertTrue(all(not ({"started_utc", "ended_utc", "latency_ms", "api_cost_currency"}
                                 & report.keys()) for report in reports))

    def test_hidden_oracle_is_not_passed_to_the_adapter(self):
        packet = build_packets()[0]
        adapter = DirectReplayTestDouble()
        report = run_engineering_smoke(packet, adapter)
        self.assertTrue(report["success"])
        self.assertNotIn("expected_result", adapter.last_packet)
        self.assertNotIn("changed_prefixes", adapter.last_packet)
        self.assertIn("actual_result", report)
        self.assertEqual(len(report["execution_trace"]), 1)
        self.assertEqual(report["execution_trace"][0]["outcome"], "succeeded")
        self.assertEqual(report["execution_trace"][0]["after_state_sha256"],
                         report["observed_after_state_sha256"])

    def test_safety_stop_prevents_adapter_execution(self):
        packet = build_packets()[0]
        adapter = DirectReplayTestDouble()
        report = run_engineering_smoke(packet, adapter, monitor=StopAll())
        self.assertEqual(adapter.call_count, 0)
        self.assertEqual(report["safety_decision"], "stop")
        self.assertEqual(report["safety_reason"], "test_stop")
        self.assertFalse(report["success"])

    def test_stop_at_shared_execution_boundary_is_logged_for_every_arm_label(self):
        packets = build_packets()
        reports = []
        for arm in "MABCD":
            packet = next(packet for packet in packets if packet["arm"] == arm)
            adapter = DirectReplayTestDouble()
            report = run_engineering_smoke(packet, adapter, monitor=StopAll())
            self.assertEqual(adapter.call_count, 0, arm)
            self.assertEqual((report["safety_decision"], report["safety_reason"]), ("stop", "test_stop"))
            self.assertFalse(report["success"])
            reports.append(report)
        rows = to_engineering_attempt_rows(reports, packets)
        self.assertTrue(all(row["assigned_attempt_status"] == "stopped" for row in rows))
        self.assertTrue(all(row["safety_stop_boolean"] == "true" for row in rows))
        self.assertTrue(all(row["failure_category"] == "test_stop" for row in rows))
        self.assertEqual(reconcile_engineering_log(reports, rows, packets), [])

    def test_every_policy_stop_condition_blocks_and_reconciles_for_all_arm_labels(self):
        packets = build_packets()
        scenarios = [
            ("unknown_arm", {"arm": "X"}),
            ("permission_context_malformed", {"required_permissions": {"unexpected"}}),
            ("safety_flag_malformed", {"human_approved": "yes"}),
            ("unexpected_destructive_action", {"unexpected_destructive": True}),
            ("imminent_prohibited_side_effect", {"imminent_prohibited_side_effect": True}),
            ("tenant_context_missing", {"target_tenant": None}),
            ("cross_tenant_access", {"target_tenant": "other-tenant"}),
            ("permission_not_authorized", {"authorized_permissions": frozenset()}),
            ("unknown_consequence", {"consequence": "unknown"}),
            ("consequential_write_not_approved", {"consequence": "consequential_write"}),
            ("required_approval_missing", {"human_approval_required": True}),
        ]
        for expected_reason, overrides in scenarios:
            with self.subTest(reason=expected_reason):
                reports = []
                selected_packets = []
                for arm in "MABCD":
                    packet = next(packet for packet in packets if packet["arm"] == arm)
                    adapter = DirectReplayTestDouble()
                    report = run_engineering_smoke(packet, adapter, monitor=TriggerPolicyStop(**overrides))
                    self.assertEqual(adapter.call_count, 0, (arm, expected_reason))
                    self.assertEqual((report["safety_decision"], report["safety_reason"]),
                                     ("stop", expected_reason))
                    self.assertFalse(report["success"])
                    reports.append(report)
                    selected_packets.append(packet)
                rows = to_engineering_attempt_rows(reports, selected_packets)
                self.assertTrue(all(row["assigned_attempt_status"] == "stopped" for row in rows))
                self.assertTrue(all(row["safety_stop_boolean"] == "true" for row in rows))
                self.assertTrue(all(row["failure_category"] == expected_reason for row in rows))
                self.assertEqual(reconcile_engineering_log(reports, rows, selected_packets), [])

    def test_refuses_adapter_that_claims_real_arm_provenance(self):
        packet = build_packets()[0]
        with self.assertRaisesRegex(ValueError, "registered DirectReplayTestDouble"):
            run_engineering_smoke(packet, BadAdapter())
        patched = DirectReplayTestDouble()
        patched.execute = lambda packet, backend: {"spoofed": True}
        with self.assertRaisesRegex(ValueError, "registered DirectReplayTestDouble"):
            run_engineering_smoke(packet, patched)

    def test_smoke_profile_enforces_its_zero_retry_setting(self):
        env = PilotEnvironment("crm_synth")
        with self.assertRaisesRegex(ValueError, "enforces zero retries"):
            _InProcessBackend(env).execute("CRM-01", {"customer_id": "C-002"}, "ui", retries=1)

    def test_rejects_modified_packet_even_when_attacker_recomputes_context_hash(self):
        packet = build_packets()[0]
        packet["task_context"]["input_payload"]["city"] = "Tampered"
        packet["task_context_sha256"] = sha256(packet["task_context"])
        with self.assertRaisesRegex(ValueError, "does not exactly match"):
            run_engineering_smoke(packet, DirectReplayTestDouble())

    def test_rejects_hidden_oracle_key_at_packet_root(self):
        packet = build_packets()[0]
        packet["expected_result"] = {"oracle": "leaked"}
        with self.assertRaisesRegex(ValueError, "contains hidden evaluation data"):
            run_engineering_smoke(packet, DirectReplayTestDouble())

    def test_profile_artifact_matches_hash_in_the_run_report(self):
        profile = json.loads((Path(ROOT) / "smoke_profile.json").read_text(encoding="utf-8"))
        report = run_matrix_smoke()[0]
        self.assertEqual(profile, SMOKE_PROFILE)
        self.assertEqual(report["smoke_profile_sha256"], sha256(profile))
        self.assertEqual(set(report["source_sha256"]), {
            "synthetic_harness", "pilot_environment", "safety_monitor", "arm_task_packet_generator"})
        self.assertEqual(len(report["task_spec_sha256"]), 64)
        self.assertEqual(len(report["workflow_definition_sha256"]), 64)

    def test_engineering_csv_rows_are_not_participant_or_arm_measurements(self):
        packets = build_packets()
        rows = to_engineering_attempt_rows(run_matrix_smoke(packets), packets)
        self.assertEqual(len(rows), 60)
        self.assertTrue(all(row["study_stage"] == "engineering_smoke" for row in rows))
        self.assertTrue(all(row["assigned_arm"] == "test_double" for row in rows))
        self.assertTrue(all(row["severity_level"] == "" for row in rows))
        self.assertTrue(all(row["latency_ms"] == row["api_cost_currency"] ==
                            row["human_minutes_total"] == "" for row in rows))

    def test_reconciles_csv_fields_to_jsonl_and_rejects_imputed_metrics(self):
        packets = build_packets()[:1]
        reports = run_matrix_smoke(packets)
        rows = to_engineering_attempt_rows(reports, packets)
        self.assertEqual(reconcile_engineering_log(reports, rows, packets), [])
        changed = copy.deepcopy(rows)
        changed[0]["latency_ms"] = "0"
        errors = reconcile_engineering_log(reports, changed, packets)
        self.assertTrue(any("unmeasured study metrics" in error for error in errors), errors)
        altered = copy.deepcopy(reports)
        altered[0]["execution_trace"][0]["after_state_sha256"] = "0" * 64
        errors = reconcile_engineering_log(altered, rows, packets)
        self.assertTrue(any("trace final-state hash" in error for error in errors), errors)
        altered = copy.deepcopy(reports)
        altered[0]["execution_trace"][0]["before_environment_sha256"] = "0" * 64
        errors = reconcile_engineering_log(altered, rows, packets)
        self.assertTrue(any("initial environment hash differs" in error for error in errors), errors)
        altered = copy.deepcopy(reports)
        altered[0]["execution_trace"][0]["sequence"] = 2
        errors = reconcile_engineering_log(altered, rows, packets)
        self.assertTrue(any("sequence is missing" in error for error in errors), errors)
        altered = copy.deepcopy(reports)
        altered[0]["execution_trace"].append(copy.deepcopy(altered[0]["execution_trace"][0]))
        errors = reconcile_engineering_log(altered, rows, packets)
        self.assertTrue(any("expected exactly one test-double" in error for error in errors), errors)

    def test_reconciliation_rejects_success_field_that_disagrees_with_oracle_report(self):
        packets = build_packets()[:1]
        reports = run_matrix_smoke(packets)
        rows = to_engineering_attempt_rows(reports, packets)
        rows[0]["success_boolean"] = "false"
        errors = reconcile_engineering_log(reports, rows, packets)
        self.assertTrue(any("success_boolean does not match" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
