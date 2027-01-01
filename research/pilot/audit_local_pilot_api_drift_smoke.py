"""Custodian-only audit of the frozen synthetic API field-rename scenario."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "api_drift_smoke_20261123"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_hash(value) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def rename_key(value, old: str, new: str):
    if isinstance(value, list):
        return [rename_key(item, old, new) for item in value]
    if not isinstance(value, dict):
        return value
    return {(new if key == old else key): rename_key(child, old, new)
            for key, child in value.items()}


def main() -> None:
    client = json.loads((RUN / "client_report.json").read_text(encoding="utf-8"))
    server = json.loads((RUN / "server_report.json").read_text(encoding="utf-8"))
    tasks = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
    responses = client["client_responses"]
    attempts = server["attempts"]
    by_id = {item["attempt_id"]: item for item in attempts}
    crm_task = tasks["CRM-04"]
    inv_task = tasks["INV-04"]
    crm_field = client["client_adaptation"]["crm_v2_identifier_field_observed"]
    inv_field = client["client_adaptation"]["inventory_v2_identifier_field_observed"]
    crm_expected = rename_key(crm_task["expected_result"], "customer_id", crm_field)
    inv_expected = inv_task["expected_result"]

    checks = {
        "server_configured_frozen_breaking_field_rename": server.get("startup_scenario") == {
            "mutation": "field_rename", "change_kind": "breaking",
            "applied_out_of_band_before_requests": True},
        "startup_mutation_events_recorded_without_state_writes": (
            set(server.get("startup_mutation_events", {})) == {"CRM-04", "INV-04"}
            and all(event.get("event_type") == "mutation"
                    and event.get("mutation") == "field_rename"
                    and event.get("change_kind") == "breaking"
                    and event.get("state_changed") is False
                    and event.get("before_state_sha256") == event.get("after_state_sha256")
                    and event.get("outcome") == "succeeded"
                    for event in server["startup_mutation_events"].values())),
        "both_contracts_publish_version_two_fields": (
            responses["crm_contract"]["body"].get("api_version") == 2
            and crm_field == "account_id"
            and responses["inventory_contract"]["body"].get("api_version") == 2
            and inv_field == "item_sku"),
        "crm_stale_version_rejected_without_dispatch": (
            responses["crm_stale_version"]["http_status"] == 400
            and responses["crm_stale_version"]["body"].get("error", {}).get("code") == "api_contract_drift"
            and by_id["api-engineering-CRM-04-0001"]["trace"] == []
            and by_id["api-engineering-CRM-04-0001"]["state_changed"] is False),
        "crm_old_schema_rejected_without_dispatch": (
            responses["crm_old_schema"]["http_status"] == 400
            and responses["crm_old_schema"]["body"].get("error", {}).get("code") == "invalid_payload"
            and by_id["api-engineering-CRM-04-0002"]["trace"] == []
            and by_id["api-engineering-CRM-04-0002"]["state_changed"] is False),
        "crm_v2_result_matches_transformed_project_oracle": (
            responses["crm_valid"]["http_status"] == 200
            and responses["crm_valid"]["body"].get("result") == crm_expected
            and by_id["api-engineering-CRM-04-0003"]["after_state_sha256"]
            == crm_task["expected_after_state_sha256"]),
        "crm_same_key_replay_does_not_repeat_state_change": (
            responses["crm_replay"]["http_status"] == 200
            and by_id["api-engineering-CRM-04-0004"]["state_changed"] is False
            and by_id["api-engineering-CRM-04-0004"]["trace"][0].get("idempotency_replay") is True),
        "inventory_stale_version_rejected_without_dispatch": (
            responses["inventory_stale_version"]["http_status"] == 400
            and responses["inventory_stale_version"]["body"].get("error", {}).get("code") == "api_contract_drift"
            and by_id["api-engineering-INV-04-0005"]["trace"] == []
            and by_id["api-engineering-INV-04-0005"]["state_changed"] is False),
        "inventory_v2_result_matches_project_oracle": (
            responses["inventory_valid"]["http_status"] == 200
            and responses["inventory_valid"]["body"].get("result") == inv_expected
            and by_id["api-engineering-INV-04-0006"]["after_state_sha256"]
            == inv_task["expected_after_state_sha256"]),
        "public_state_matches_custodian_attempt_hashes": (
            canonical_hash(responses["crm_state_before"]["body"]["application_state"])
            == by_id["api-engineering-CRM-04-0001"]["before_state_sha256"]
            and canonical_hash(responses["crm_state_after"]["body"]["application_state"])
            == by_id["api-engineering-CRM-04-0004"]["after_state_sha256"]
            and canonical_hash(responses["inventory_state_before"]["body"]["application_state"])
            == by_id["api-engineering-INV-04-0005"]["before_state_sha256"]
            and canonical_hash(responses["inventory_state_after"]["body"]["application_state"])
            == by_id["api-engineering-INV-04-0006"]["after_state_sha256"]),
        "all_attempt_traces_validate": all(not attempt["trace_validation_errors"] for attempt in attempts),
        "client_has_no_evaluator_fields": client["evaluator_fields_in_client_responses"] is False
            and not any(key in json.dumps(client, ensure_ascii=False) for key in
                        ("expected_result", "changed_prefixes", "expected_after_state_sha256",
                         "oracle_targets", "sealed_stage_b", "oracle_comparison")),
        "server_report_not_study_evidence": server["claim_eligible_as_arm_result"] is False
            and client["claim_eligible_as_arm_result"] is False,
    }
    passed = all(checks.values()) and len(attempts) == 6 and client["attempted_requests"] == 12
    report = {
        "audit_version": "local-pilot-api-drift-custodian-audit-1",
        "scope": "post-freeze project-oracle comparison for one synthetic breaking field rename",
        "input_sha256": {
            "client_report.json": sha(RUN / "client_report.json"),
            "server_report.json": sha(RUN / "server_report.json"),
            "task_specs.json": sha(ROOT / "task_specs.json"),
            "local_pilot_api.py": sha(ROOT / "local_pilot_api.py"),
            "public_api_contracts.json": sha(ROOT / "public_api_contracts.json"),
        },
        "checks": checks,
        "http_request_count": client["attempted_requests"],
        "application_attempt_count": len(attempts),
        "independent_oracle_review": False,
        "study_arm_eligible": False,
        "parity_assessed": False,
        "passed": passed,
        "interpretation": (
            "The service applied the frozen field rename before requests; stale version and old-schema "
            "clients rejected before backend dispatch; updated contracts allowed both API operations, "
            "which matched transformed/project-authored outputs and state hashes. This is local synthetic "
            "engineering only, not autonomous repair, independent validation, a study arm, or parity evidence."
        ),
    }
    output = RUN / "custodian_audit.json"
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": passed, "checks": checks, "report": str(output)}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
