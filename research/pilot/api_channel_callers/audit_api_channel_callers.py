"""Post-freeze custodian audit for the B/C/D API caller engineering matrix."""
from __future__ import annotations

import hashlib
import json
import tempfile
import importlib.util
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
TASKS = json.loads((ROOT.parent / "task_specs.json").read_text(encoding="utf-8"))["tasks"]

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def canonical_hash(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                  ensure_ascii=True, allow_nan=False).encode()).hexdigest()

def rename_key(value, old: str, new: str):
    if isinstance(value, list): return [rename_key(v, old, new) for v in value]
    if not isinstance(value, dict): return value
    return {(new if k == old else k): rename_key(v, old, new) for k, v in value.items()}

CALLER_SOURCES = {"B": ROOT / "caller_b_fixed.py",
                  "C": ROOT / "caller_c_supplied.py",
                  "D": ROOT / "caller_d_lifecycle.py"}

def load_report(arm: str, scenario: str, side: str) -> dict:
    return json.loads((RUNS / f"{arm}_{scenario}_{side}.json").read_text(encoding="utf-8"))

def main() -> None:
    checks = {}
    source_paths = {
        "local_pilot_api.py": ROOT.parent / "local_pilot_api.py",
        "public_api_contracts.json": ROOT.parent / "public_api_contracts.json",
        "pilot_environment.py": ROOT.parent.parent.parent / "prototype" / "pilot_environment.py",
        "safety_monitor.py": ROOT.parent / "safety_monitor.py",
        "api_channel_common.py": ROOT / "api_channel_common.py",
        "task_inputs.json": ROOT / "task_inputs.json",
        "engineering_limits.json": ROOT / "engineering_limits.json",
    }
    for arm in ("B", "C", "D"):
        for scenario in ("baseline", "changed"):
            client = load_report(arm, scenario, "client")
            server = load_report(arm, scenario, "server")
            label = f"{arm}_{scenario}"
            checks[f"{label}_client_server_classification"] = (
                client["claim_eligible_as_arm_result"] is False
                and client["parity_assessed"] is False
                and server["claim_eligible_as_arm_result"] is False
                and client["classification"] == "synthetic_engineering_only_not_study_arm_result")
            checks[f"{label}_server_arm_label_matches_caller_type"] = (
                server["assigned_arm_label_for_monitor_only"] == arm)
            checks[f"{label}_source_hashes_match_captured_evidence"] = (
                all(client["source_sha256"].get(name) == sha(path)
                    for name, path in source_paths.items()
                    if name in {"api_channel_common.py", "task_inputs.json", "engineering_limits.json"})
                and client["source_sha256"].get("caller") == (
                    sha(CALLER_SOURCES[arm]) if arm != "C"
                    else "d2e94e0ea6411ab0aea682b5fb1f7e554b55baa56df1b0fce036b3c7057998e9")
                and all(server["source_sha256"].get(name) == sha(path)
                        for name, path in source_paths.items()
                        if name in {"local_pilot_api.py", "public_api_contracts.json",
                                    "pilot_environment.py", "safety_monitor.py"}))
            if scenario == "changed":
                checks[f"{label}_startup_change_recorded"] = (
                    server.get("startup_scenario", {}).get("mutation") == "field_rename"
                    and set(server.get("startup_mutation_events", {})) == {"CRM-04", "INV-04"}
                    and all(event.get("state_changed") is False
                            and event.get("before_state_sha256") == event.get("after_state_sha256")
                            for event in server["startup_mutation_events"].values()))
            checks[f"{label}_attempt_log_shape"] = (
                len(server["attempts"]) == 2
                and {a["workflow_id"] for a in server["attempts"]} == {"CRM-04", "INV-04"}
                and all(not a["trace_validation_errors"] for a in server["attempts"]))
            for workflow_id in ("CRM-04", "INV-04"):
                client_call = client["calls"][workflow_id]
                attempt = next(a for a in server["attempts"] if a["workflow_id"] == workflow_id)
                operation_ok = client_call["http_status"] == 200
                if scenario == "changed" and arm == "B":
                    operation_ok = (client_call["http_status"] == 400
                                    and client_call["body"].get("error", {}).get("code") == "api_contract_drift"
                                    and attempt["error_code"] == "api_contract_drift"
                                    and attempt["trace"] == [] and attempt["state_changed"] is False
                                    and attempt["before_state_sha256"] == attempt["after_state_sha256"])
                else:
                    expected = TASKS[workflow_id]["expected_result"]
                    if scenario == "changed" and workflow_id == "CRM-04":
                        expected = rename_key(expected, "customer_id", "account_id")
                    operation_ok = (operation_ok
                                    and client_call["body"].get("result") == expected
                                    and attempt["result"] == expected
                                    and attempt["outcome"] == "completed"
                                    and attempt["after_state_sha256"] == TASKS[workflow_id]["expected_after_state_sha256"])
                checks[f"{label}_{workflow_id}_expected_behavior"] = operation_ok
                checks[f"{label}_{workflow_id}_request_is_shared_input"] = (
                    attempt["payload"] in [
                        TASKS[workflow_id]["payload"],
                        rename_key(TASKS[workflow_id]["payload"], "customer_id", "account_id"),
                        rename_key(TASKS[workflow_id]["payload"], "sku", "item_sku"),
                    ])
    for workflow_id in ("CRM-04", "INV-04"):
        starts = []
        for arm in ("B", "C", "D"):
            for scenario in ("baseline", "changed"):
                server = load_report(arm, scenario, "server")
                attempt = next(a for a in server["attempts"] if a["workflow_id"] == workflow_id)
                starts.append(attempt["before_state_sha256"])
        checks[f"{workflow_id}_clean_reset_state_equal_across_six_runs"] = len(set(starts)) == 1
    b0, b1 = load_report("B", "baseline", "client"), load_report("B", "changed", "client")
    checks["B_is_fixed_immutable_v1_caller"] = (
        b0["caller_details"]["supports_self_modification"] is False
        and b1["source_sha256"]["caller"] == b0["source_sha256"]["caller"])

    # The original supplied artifact is separate from the maintained runtime state.
    c_artifact = json.loads((ROOT / "c_supplied_tool_v1.json").read_text())
    c_state = json.loads((RUNS / "c_supplied_tool_state.json").read_text())
    c_changed = load_report("C", "changed", "client")["caller_details"]
    checks["C_v1_artifact_preserved_and_state_maintained_separately"] = (
        c_artifact["contracts"]["CRM-04"]["api_version"] == 1
        and c_artifact["contracts"]["INV-04"]["api_version"] == 1
        and len(c_artifact["history"]) == 0
        and c_state["contracts"]["CRM-04"] == {"api_version": 2, "identifier_field": "account_id"}
        and c_state["contracts"]["INV-04"] == {"api_version": 2, "identifier_field": "item_sku"}
        and len(c_state["history"]) == 2
        and load_report("C", "baseline", "client")["caller_details"]["maintenance_events"] == []
        and load_report("C", "baseline", "client")["caller_details"]["frozen_v1_artifact_sha256"]
            == sha(ROOT / "c_supplied_tool_v1.json")
        and len(c_changed["maintenance_events"]) == 2
        and c_changed["human_or_assigned_system_maintenance_minutes"] is None
        and c_changed["frozen_v1_artifact_sha256"] == sha(ROOT / "c_supplied_tool_v1.json"))
    checks["C_historical_reports_are_preserved_as_pre_fix_evidence"] = (
        load_report("C", "baseline", "client")["source_sha256"]["caller"]
            == "d2e94e0ea6411ab0aea682b5fb1f7e554b55baa56df1b0fce036b3c7057998e9"
        and c_changed.get("human_or_assigned_system_maintenance_minutes") is None)

    # A failed API execution must not erase a completed supplied-tool update.
    c_module_path = ROOT / "caller_c_supplied.py"
    spec = importlib.util.spec_from_file_location("caller_c_supplied_probe", c_module_path)
    c_module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(c_module)
    with tempfile.TemporaryDirectory(prefix="c-maintenance-failure-probe-") as tmp:
        temp_root = Path(tmp)
        state_path = temp_root / "maintained.json"
        output_path = temp_root / "report.json"

        def fake_request(_base_url, path):
            workflow_id = path.split("/")[-1]
            return {"body": {"api_version": 2, "identifier_field":
                    "account_id" if workflow_id == "CRM-04" else "item_sku"}}

        def fake_execute(*_args, **_kwargs):
            return {"http_status": 400, "body": {"status": "failed",
                    "error": {"code": "synthetic_failure"}}}

        with patch.object(c_module, "request", side_effect=fake_request), \
             patch.object(c_module, "execute", side_effect=fake_execute), \
             patch("sys.argv", ["caller_c_supplied.py", "--scenario", "changed",
                                "--output", str(output_path), "--state-path", str(state_path)]):
            c_module.main()
        probe_state = json.loads(state_path.read_text(encoding="utf-8"))
        probe_report = json.loads(output_path.read_text(encoding="utf-8"))
        checks["C_failure_probe_preserves_maintenance_and_reports_execution_failure"] = (
            len(probe_state["history"]) == 2
            and probe_state["contracts"]["CRM-04"] ==
                {"api_version": 2, "identifier_field": "account_id"}
            and probe_report["caller_details"]["maintenance_completed"] is True
            and probe_report["caller_details"]["execution_completed"] is False
            and probe_report["calls"]["CRM-04"]["http_status"] == 400
            and probe_report["calls"]["CRM-04"]["body"]["status"] == "failed")

    d_reg_path = RUNS / "d_candidate_registry.json"
    d_reg = json.loads(d_reg_path.read_text())
    d_keys = d_reg["candidates"]
    digest_ok = True
    for candidate in d_keys.values():
        frozen = dict(candidate)
        candidate_hash = frozen.pop("candidate_sha256", None)
        digest_ok = digest_ok and candidate_hash == hashlib.sha256(json.dumps(
            frozen, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    checks["D_registry_keeps_v1_and_admits_schema_specific_v2"] = (
        len(d_keys) == 4
        and len(d_reg["events"]) == 6
        and all(event["event"] == "generate_validate_register" for event in d_reg["events"][:4])
        and all(event["event"] == "exact_contract_reuse" for event in d_reg["events"][4:])
        and {candidate["identifier_field"] for candidate in d_keys.values()} ==
            {"customer_id", "sku", "account_id", "item_sku"}
        and all(candidate["minimal_contract_check_passed"] is True
                and candidate["full_json_schema_validation_performed"] is False
                and candidate["payload_validation_delegated_to_api_server"] is True
                for candidate in d_keys.values())
        and digest_ok)
    d_changed = load_report("D", "changed", "client")["caller_details"]
    checks["D_changed_candidates_are_exact_schema_registered"] = (
        set(d_changed["selected_candidates"]) == {"CRM-04", "INV-04"}
        and all(row["action"] == "generated_registered" for row in d_changed["selected_candidates"].values())
        and d_changed["generation_method"] == "deterministic contract-to-field mapping; no LLM"
        and d_changed["repair_generalization_claim"] is False)
    d_replay = load_report("D", "changed-replay", "client")
    d_changed_first = load_report("D", "changed", "client")
    d_replay_server = json.loads((RUNS / "D_changed_replay_server.json").read_text())
    checks["D_changed_replay_selects_the_same_registered_candidates"] = (
        all(d_replay["caller_details"]["selected_candidates"][workflow]["action"] == "exact_contract_reuse"
            and d_replay["caller_details"]["selected_candidates"][workflow]["candidate_sha256"]
                == d_changed_first["caller_details"]["selected_candidates"][workflow]["candidate_sha256"]
            for workflow in ("CRM-04", "INV-04")))
    checks["D_replay_is_idempotent_without_repeating_writes"] = (
        all(d_replay["calls"][workflow]["http_status"] == 200
            for workflow in ("CRM-04", "INV-04"))
        and len(d_replay_server["attempts"]) == 4
        and all(attempt["state_changed"] is False
                and attempt["trace"]
                and attempt["trace"][0].get("idempotency_replay") is True
                for attempt in d_replay_server["attempts"][2:]))

    forbidden = ("expected_result", "changed_prefixes", "expected_after_state_sha256",
                 "oracle_targets", "sealed_stage_b", "oracle_comparison")
    checks["client_reports_exclude_oracle_fields"] = all(
        not any(term in json.dumps(load_report(arm, scenario, "client"), ensure_ascii=False)
                for term in forbidden)
        for arm in ("B", "C", "D") for scenario in ("baseline", "changed")) and not any(
            term in json.dumps(d_replay, ensure_ascii=False) for term in forbidden)
    input_hashes = {load_report(arm, scenario, "client")["source_sha256"]["task_inputs.json"]
                    for arm in ("B", "C", "D") for scenario in ("baseline", "changed")}
    input_hashes.add(d_replay["source_sha256"]["task_inputs.json"])
    checks["all_callers_share_frozen_input_packet_hash"] = (
        len(input_hashes) == 1 and next(iter(input_hashes)) == sha(ROOT / "task_inputs.json"))
    checks["shared_input_packet_excludes_oracle_and_mutation_labels"] = (
        json.loads((ROOT / "task_inputs.json").read_text())["oracle_data_included"] is False
        and json.loads((ROOT / "task_inputs.json").read_text())["mutation_labels_included"] is False)
    passed = all(checks.values())
    report = {
        "audit_version": "api-channel-callers-custodian-audit-1",
        "classification": "post-freeze local project-oracle engineering comparison",
        "checks": checks,
        "input_sha256": {
            "caller_protocol.json": sha(ROOT / "caller_protocol.json"),
            "task_inputs.json": sha(ROOT / "task_inputs.json"),
            "engineering_limits.json": sha(ROOT / "engineering_limits.json"),
            "task_specs.json": sha(ROOT.parent / "task_specs.json"),
        },
        "client_server_report_sha256": {
            f"{arm}_{scenario}_{side}": sha(RUNS / f"{arm}_{scenario}_{side}.json")
            for arm in ("B", "C", "D") for scenario in ("baseline", "changed")
            for side in ("client", "server")
        },
        "d_changed_replay_client_sha256": sha(RUNS / "D_changed-replay_client.json"),
        "d_changed_replay_server_sha256": sha(RUNS / "D_changed_replay_server.json"),
        "passed": passed,
        "study_arm_eligible": False,
        "parity_assessed": False,
        "workflow_coverage": ["CRM-04", "INV-04"],
        "arms_exercised": ["B_fixed", "C_supplied", "D_lifecycle_engineering"],
        "interpretation": (
            "The fixed caller succeeds on v1 and fails closed after field rename; the supplied-tool fixture "
            "updates a persistent mapping; the deterministic D-style fixture derives/registers schema-specific "
            "mappings. These are three project-authored engineering mechanisms, not independently authored or "
            "budget-matched study arms. No M/A result, human maintenance cost, general LLM generation, or parity claim follows."
        ),
    }
    out = RUNS / "custodian_matrix_audit.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"passed": passed, "check_count": len(checks),
                      "failed": [key for key, value in checks.items() if not value],
                      "report": str(out)}, indent=2))
    if not passed: raise SystemExit(1)

if __name__ == "__main__":
    main()
