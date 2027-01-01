"""Custodian-side comparison of frozen JSON API engineering smoke outputs.

The public API client has no evaluator targets. This later audit reads the
project-authored task oracle and must never be handed back as arm input.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "api_smoke_20261123"
TASKS_PATH = ROOT / "task_specs.json"
CONTRACT_PATH = ROOT / "public_api_contracts.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matches_schema(value, schema: dict) -> bool:
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            return False
        props = schema.get("properties", {})
        if any(key not in props for key in schema.get("required", [])):
            return False
        if schema.get("additionalProperties") is False and any(key not in props for key in value):
            return False
        return all(key not in props or matches_schema(child, props[key]) for key, child in value.items())
    if kind == "array":
        return isinstance(value, list) and all(matches_schema(row, schema.get("items", {})) for row in value)
    if kind == "string":
        return isinstance(value, str) and ("const" not in schema or value == schema["const"]) \
            and ("enum" not in schema or value in schema["enum"])
    if kind == "integer":
        return type(value) is int
    if kind == "number":
        return type(value) in (int, float)
    if kind == "boolean":
        return type(value) is bool
    return False


def main() -> None:
    client = json.loads((RUN / "client_report.json").read_text(encoding="utf-8"))
    server = json.loads((RUN / "server_report.json").read_text(encoding="utf-8"))
    tasks = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    responses = client["client_responses"]
    attempts = server["attempts"]
    contracts = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))

    outcomes = {}
    for key, workflow_id in (("crm_valid_execute", "CRM-04"),
                             ("inventory_valid_execute", "INV-04")):
        response = responses[key]
        result = response["body"].get("result")
        match = [a for a in attempts if a["workflow_id"] == workflow_id and a["outcome"] == "completed"]
        task = tasks[workflow_id]
        outcomes[workflow_id] = {
            "http_200_completed": response["http_status"] == 200 and response["body"].get("status") == "completed",
            "result_exact_match_to_project_task_oracle": result == task["expected_result"],
            "expected_completed_attempt_count": len(match) == (2 if workflow_id == "CRM-04" else 1),
            "final_state_hash_matches_project_target": bool(match) and match[-1]["after_state_sha256"] == task["expected_after_state_sha256"],
            "trace_valid": bool(match) and all(a["trace_validation_errors"] == [] for a in match),
            "idempotent_replay_does_not_change_final_state": (
                workflow_id != "CRM-04" or (len(match) == 2 and match[1]["state_changed"] is False
                                            and match[1]["trace"][0].get("idempotency_replay") is True)),
        }

    stale = responses["crm_stale_version"]
    wrong_identifier = responses["crm_wrong_identifier_header"]
    extra = responses["crm_extra_key"]
    invalid_enum = responses["crm_invalid_enum"]
    origin = responses["wrong_origin"]
    stale_attempts = [a for a in attempts if a["error_code"] == "api_contract_drift"]
    invalid_attempts = [a for a in attempts if a["error_code"] == "invalid_payload"]
    stale_version_attempts = [a for a in stale_attempts if a["api_version_header"] == 2]
    wrong_identifier_attempts = [a for a in stale_attempts if a["identifier_field_header"] == "wrong_identifier"]
    extra_key_attempts = [a for a in invalid_attempts if a["payload"].get("records", [{}])[0].get("unexpected") == "reject"]
    invalid_enum_attempts = [a for a in invalid_attempts if a["payload"].get("records", [{}])[0].get("status") == "deleted"]
    checks = {
        "stale_contract_rejected_with_unchanged_state": (
            stale["http_status"] == 400 and stale["body"].get("error", {}).get("code") == "api_contract_drift"
            and len(stale_version_attempts) == 1 and not stale_version_attempts[0]["state_changed"]
            and stale_version_attempts[0]["before_state_sha256"] == stale_version_attempts[0]["after_state_sha256"]
            and stale_version_attempts[0]["trace"] == []),
        "wrong_identifier_header_rejected_before_dispatch": (
            wrong_identifier["http_status"] == 400
            and wrong_identifier["body"].get("error", {}).get("code") == "api_contract_drift"
            and len(wrong_identifier_attempts) == 1 and not wrong_identifier_attempts[0]["state_changed"]
            and wrong_identifier_attempts[0]["trace"] == []),
        "extra_key_rejected_before_backend_dispatch": (
            extra["http_status"] == 400 and extra["body"].get("error", {}).get("code") == "invalid_payload"
            and len(extra_key_attempts) == 1 and not extra_key_attempts[0]["state_changed"]
            and extra_key_attempts[0]["trace"] == []),
        "enum_violation_rejected_before_backend_dispatch": (
            invalid_enum["http_status"] == 400
            and invalid_enum["body"].get("error", {}).get("code") == "invalid_payload"
            and len(invalid_enum_attempts) == 1 and not invalid_enum_attempts[0]["state_changed"]
            and invalid_enum_attempts[0]["trace"] == []),
        "same_key_same_request_replayed_without_second_state_change": (
            responses["crm_valid_execute"]["body"].get("result")
            == responses["crm_idempotent_replay"]["body"].get("result")
            and responses["crm_idempotent_replay"]["http_status"] == 200
            and len([a for a in attempts if a["workflow_id"] == "CRM-04" and a["outcome"] == "completed"]) == 2
            and any(a["workflow_id"] == "CRM-04" and a["state_changed"] is False
                    and a["trace"] and a["trace"][0].get("idempotency_replay") is True for a in attempts)),
        "foreign_origin_rejected_before_attempt": (
            origin["http_status"] == 403 and len(attempts) == 7),
        "client_report_excludes_evaluator_fields": (
            client["evaluator_fields_in_client_responses"] is False
            and not any(term in json.dumps(client, ensure_ascii=False) for term in
                        ("expected_result", "changed_prefixes", "expected_after_state_sha256",
                         "oracle_targets", "sealed_stage_b", "oracle_comparison"))),
        "server_report_claim_ineligible": server["claim_eligible_as_arm_result"] is False,
        "all_server_trace_checks_empty": all(not a["trace_validation_errors"] for a in attempts),
        "success_responses_match_published_schemas": all(
            matches_schema(responses[key]["body"], contracts["operations"][workflow_id]["response_schema"])
            for key, workflow_id in (("crm_valid_execute", "CRM-04"),
                                     ("crm_idempotent_replay", "CRM-04"),
                                     ("inventory_valid_execute", "INV-04"))),
        "error_responses_match_published_schema": all(
            matches_schema(responses[key]["body"], contracts["error_response_schema"])
            for key in ("crm_stale_version", "crm_wrong_identifier_header", "crm_extra_key",
                        "crm_invalid_enum", "wrong_origin")),
    }
    all_pass = (all(all(v.values()) for v in outcomes.values()) and all(checks.values()))
    report = {
        "audit_version": "local-pilot-api-custodian-audit-1",
        "scope": "post-freeze comparison to the project-authored task oracle; engineering only",
        "input_sha256": {
            "client_report.json": sha(RUN / "client_report.json"),
            "server_report.json": sha(RUN / "server_report.json"),
            "task_specs.json": sha(TASKS_PATH),
            "public_api_contracts.json": sha(CONTRACT_PATH),
            "local_pilot_api.py": sha(ROOT / "local_pilot_api.py"),
        },
        "valid_operation_comparisons": outcomes,
        "negative_boundary_checks": checks,
        "attempt_counts": {"http_requests": client["attempted_requests"],
                           "application_attempts": server["attempt_count"]},
        "independent_oracle_review": False,
        "study_arm_eligible": False,
        "parity_assessed": False,
        "passed": all_pass,
        "interpretation": (
            "The synthetic JSON route and two API-channel operations match the project-authored outputs/state hashes; "
            "the same-key replay leaves state unchanged, and stale-version, malformed-payload, and Origin controls "
            "behave as specified. This is not independent "
            "validation, a B/C/D adapter, an A computer-use result, participant evidence, or parity assessment."
        ),
    }
    out = RUN / "custodian_audit.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"passed": all_pass, "valid_workflows": list(outcomes),
                      "checks": checks, "report": str(out)}, indent=2))
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
