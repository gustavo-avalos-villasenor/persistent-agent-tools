"""Exercise frozen API field-rename behavior with synthetic contracts only.

The client derives v2 identifier fields from public contract responses and
keeps the baseline payloads solely for stale-client rejection probes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8774"
OUT = ROOT / "api_drift_smoke_20261123"
OUT.mkdir(parents=True, exist_ok=True)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(path: str, *, payload=None, headers=None) -> dict:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = dict(headers or {})
    if body is not None:
        request_headers["Content-Type"] = "application/json"
    request = Request(BASE + path, data=body, headers=request_headers,
                      method="POST" if body is not None else "GET")
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as exc:
        response = exc
    raw = response.read()
    return {"http_status": response.status,
            "body": json.loads(raw.decode("utf-8"))}


def rename_key(value, old: str, new: str):
    if isinstance(value, list):
        return [rename_key(item, old, new) for item in value]
    if not isinstance(value, dict):
        return value
    return {(new if key == old else key): rename_key(child, old, new)
            for key, child in value.items()}


def execute_headers(version: int, field: str, key: str) -> dict[str, str]:
    return {"X-API-Version": str(version), "X-Identifier-Field": field,
            "Idempotency-Key": key}


def main() -> None:
    crm_contract = call("/api/v1/workflows/CRM-04")
    crm_state_before = call("/api/v1/workflows/CRM-04/state")
    crm_v2 = crm_contract["body"]
    crm_field = crm_v2["identifier_field"]
    crm_payload_v1 = {
        "records": [
            {"customer_id": "C-002", "name": "Synthetic Two", "email": "two@example.test",
             "city": "León", "status": "active"},
            {"customer_id": "C-003", "name": "Synthetic Three", "email": "three@example.test",
             "city": "Oaxaca", "status": "pending"},
        ]}
    crm_payload_v2 = rename_key(crm_payload_v1, "customer_id", crm_field)
    crm_stale_version = call("/api/v1/workflows/CRM-04/execute", payload=crm_payload_v1,
                             headers=execute_headers(1, "customer_id", "drift-crm-stale"))
    crm_old_schema = call("/api/v1/workflows/CRM-04/execute", payload=crm_payload_v1,
                          headers=execute_headers(crm_v2["api_version"], crm_field,
                                                  "drift-crm-old-schema"))
    crm_valid = call("/api/v1/workflows/CRM-04/execute", payload=crm_payload_v2,
                     headers=execute_headers(crm_v2["api_version"], crm_field, "drift-crm-v2"))
    crm_replay = call("/api/v1/workflows/CRM-04/execute", payload=crm_payload_v2,
                      headers=execute_headers(crm_v2["api_version"], crm_field, "drift-crm-v2"))
    crm_state_after = call("/api/v1/workflows/CRM-04/state")

    inv_contract = call("/api/v1/workflows/INV-04")
    inv_state_before = call("/api/v1/workflows/INV-04/state")
    inv_v2 = inv_contract["body"]
    inv_field = inv_v2["identifier_field"]
    inv_payload_v1 = {"updates": [{"sku": "SKU-001", "quantity": 7}]}
    inv_payload_v2 = rename_key(inv_payload_v1, "sku", inv_field)
    inv_stale_version = call("/api/v1/workflows/INV-04/execute", payload=inv_payload_v1,
                             headers=execute_headers(1, "sku", "drift-inv-stale"))
    inv_valid = call("/api/v1/workflows/INV-04/execute", payload=inv_payload_v2,
                     headers=execute_headers(inv_v2["api_version"], inv_field, "drift-inv-v2"))
    inv_state_after = call("/api/v1/workflows/INV-04/state")

    responses = {
        "crm_contract": crm_contract, "crm_state_before": crm_state_before,
        "crm_stale_version": crm_stale_version, "crm_old_schema": crm_old_schema,
        "crm_valid": crm_valid, "crm_replay": crm_replay, "crm_state_after": crm_state_after,
        "inventory_contract": inv_contract, "inventory_state_before": inv_state_before,
        "inventory_stale_version": inv_stale_version, "inventory_valid": inv_valid,
        "inventory_state_after": inv_state_after,
    }
    forbidden = ("expected_result", "changed_prefixes", "expected_after_state_sha256",
                 "oracle_targets", "sealed_stage_b", "oracle_comparison")
    serialized = json.dumps(responses, ensure_ascii=False, sort_keys=True)
    hits = [key for key in forbidden if key in serialized]
    if hits:
        raise SystemExit(f"client-visible responses contain evaluator markers: {hits}")
    report = {
        "report_version": "local-pilot-api-drift-client-1",
        "study_stage": "engineering_api_drift_smoke",
        "claim_eligible_as_arm_result": False,
        "base_url": BASE,
        "attempted_requests": len(responses),
        "evaluator_fields_in_client_responses": False,
        "client_responses": responses,
        "client_adaptation": {
            "crm_v2_identifier_field_observed": crm_field,
            "inventory_v2_identifier_field_observed": inv_field,
            "renamed_payloads_derived_from_observed_contract": True,
        },
        "source_sha256": {
            Path(__file__).name: sha(Path(__file__).resolve()),
            "local_pilot_api.py": sha(ROOT / "local_pilot_api.py"),
            "public_api_contracts.json": sha(ROOT / "public_api_contracts.json"),
        },
        "limitations": [
            "One preselected synthetic breaking field-rename scenario; no autonomous discovery or repair.",
            "The client derives only the renamed key from a project-authored public schema.",
            "The server and task oracle are project-authored; this is engineering, not a study arm.",
        ],
    }
    output = OUT / "client_report.json"
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"requests": len(responses), "client_report": str(output),
                      "statuses": {key: value["http_status"] for key, value in responses.items()}},
                     indent=2))


if __name__ == "__main__":
    main()
