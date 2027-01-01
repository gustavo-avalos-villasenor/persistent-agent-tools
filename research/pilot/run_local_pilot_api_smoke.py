"""Drive a bounded loopback JSON API engineering smoke with synthetic payloads.

No expected results or oracle fields are read or emitted by this client.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:8773"
OUT = ROOT / "api_smoke_20261123"
OUT.mkdir(parents=True, exist_ok=True)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def call(path: str, *, method: str = "GET", payload=None, headers=None) -> dict:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = dict(headers or {})
    if body is not None:
        request_headers["Content-Type"] = "application/json"
    request = Request(BASE + path, data=body, headers=request_headers, method=method)
    try:
        response = urlopen(request, timeout=5)
    except HTTPError as exc:
        response = exc
    raw = response.read()
    return {"http_status": response.status,
            "content_type": response.headers.get("Content-Type"),
            "body": json.loads(raw.decode("utf-8"))}


def main() -> None:
    responses = {
        "workflow_catalog": call("/api/v1/workflows"),
        "crm_contract": call("/api/v1/workflows/CRM-04"),
        "crm_initial_state": call("/api/v1/workflows/CRM-04/state"),
        "inventory_contract": call("/api/v1/workflows/INV-04"),
        "inventory_initial_state": call("/api/v1/workflows/INV-04/state"),
        "crm_valid_execute": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id",
                     "Idempotency-Key": "engineering-crm-04-v1"},
            payload={"records": [
                {"customer_id": "C-002", "name": "Synthetic Two", "email": "two@example.test",
                 "city": "León", "status": "active"},
                {"customer_id": "C-003", "name": "Synthetic Three", "email": "three@example.test",
                 "city": "Oaxaca", "status": "pending"},
            ]}),
        "crm_idempotent_replay": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id",
                     "Idempotency-Key": "engineering-crm-04-v1"},
            payload={"records": [
                {"customer_id": "C-002", "name": "Synthetic Two", "email": "two@example.test",
                 "city": "León", "status": "active"},
                {"customer_id": "C-003", "name": "Synthetic Three", "email": "three@example.test",
                 "city": "Oaxaca", "status": "pending"},
            ]}),
        "inventory_valid_execute": call(
            "/api/v1/workflows/INV-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "sku",
                     "Idempotency-Key": "engineering-inv-04-v1"},
            payload={"updates": [{"sku": "SKU-001", "quantity": 7}]}),
        "crm_stale_version": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "2", "X-Identifier-Field": "customer_id",
                     "Idempotency-Key": "engineering-crm-04-stale"},
            payload={"records": [{"customer_id": "C-004", "name": "Synthetic Four",
                                  "email": "four@example.test", "city": "Mérida", "status": "active"}]}),
        "crm_wrong_identifier_header": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "wrong_identifier"},
            payload={"records": [{"customer_id": "C-005", "name": "Synthetic Five",
                                  "email": "five@example.test", "city": "Toluca", "status": "active"}]}),
        "crm_extra_key": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id"},
            payload={"records": [{"customer_id": "C-004", "name": "Synthetic Four",
                                  "email": "four@example.test", "city": "Mérida", "status": "active",
                                  "unexpected": "reject"}]}),
        "crm_invalid_enum": call(
            "/api/v1/workflows/CRM-04/execute", method="POST",
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id"},
            payload={"records": [{"customer_id": "C-006", "name": "Synthetic Six",
                                  "email": "six@example.test", "city": "Morelia", "status": "deleted"}]}),
        "wrong_origin": call(
            "/api/v1/workflows/INV-04/execute", method="POST",
            headers={"Origin": "http://example.invalid", "X-API-Version": "1",
                     "X-Identifier-Field": "sku"},
            payload={"updates": [{"sku": "SKU-001", "quantity": 8}]}),
    }
    serialized = json.dumps(responses, ensure_ascii=False, sort_keys=True)
    forbidden = ("expected_result", "changed_prefixes", "expected_after_state_sha256",
                 "oracle_targets", "sealed_stage_b", "oracle_comparison")
    hits = [term for term in forbidden if term in serialized]
    if hits:
        raise SystemExit(f"client-visible API response includes evaluator markers: {hits}")
    report = {
        "report_version": "local-pilot-api-client-smoke-1",
        "study_stage": "engineering_api_smoke",
        "claim_eligible_as_arm_result": False,
        "base_url": BASE,
        "attempted_requests": len(responses),
        "evaluator_fields_in_client_responses": False,
        "client_responses": responses,
        "source_sha256": {
            "run_local_pilot_api_smoke.py": sha(Path(__file__).resolve()),
            "local_pilot_api.py": sha(ROOT / "local_pilot_api.py"),
            "public_api_contracts.json": sha(ROOT / "public_api_contracts.json"),
        },
        "limitations": [
            "Loopback synthetic fixture; no independent or deployed API review.",
            "The assigned-arm monitor label does not constitute execution of that arm.",
            "Payload values are engineering inputs, not participant or confirmatory observations.",
            "The API serves only the two predeclared synthetic API-channel workflows.",
        ],
    }
    path = OUT / "client_report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"request_count": len(responses), "evaluator_fields_in_client_responses": False,
                      "http_statuses": {key: value["http_status"] for key, value in responses.items()},
                      "client_report": str(path)}, indent=2))


if __name__ == "__main__":
    main()
