"""Shared HTTP mechanics for non-study API caller engineering fixtures."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
INPUTS = json.loads((ROOT / "task_inputs.json").read_text(encoding="utf-8"))


def request(base_url: str, path: str, *, payload=None, headers=None) -> dict:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = dict(headers or {})
    if body is not None:
        request_headers["Content-Type"] = "application/json"
    req = Request(base_url + path, data=body, headers=request_headers,
                  method="POST" if body is not None else "GET")
    try:
        response = urlopen(req, timeout=5)
    except HTTPError as exc:
        response = exc
    return {"http_status": response.status,
            "body": json.loads(response.read().decode("utf-8"))}


def execute(base_url: str, workflow_id: str, payload: dict,
            api_version: int, identifier_field: str, request_id: str) -> dict:
    headers = {"X-API-Version": str(api_version),
               "X-Identifier-Field": identifier_field,
               "Idempotency-Key": request_id}
    return request(base_url, f"/api/v1/workflows/{workflow_id}/execute",
                   payload=payload, headers=headers)


def rename_identifier(payload: dict, old: str, new: str) -> dict:
    def walk(value):
        if isinstance(value, list):
            return [walk(item) for item in value]
        if not isinstance(value, dict):
            return value
        return {(new if key == old else key): walk(child) for key, child in value.items()}
    return walk(payload)


def run_report(arm: str, scenario: str, calls: dict, details: dict,
               caller_source: str) -> dict:
    caller_path = Path(caller_source).resolve()
    frozen_sources = {
        "caller": caller_path,
        "api_channel_common.py": Path(__file__).resolve(),
        "task_inputs.json": ROOT / "task_inputs.json",
        "engineering_limits.json": ROOT / "engineering_limits.json",
    }
    return {
        "report_version": "api-channel-caller-engineering-1",
        "classification": "synthetic_engineering_only_not_study_arm_result",
        "arm_label_for_caller_type_only": arm,
        "scenario_label_for_runner_only": scenario,
        "claim_eligible_as_arm_result": False,
        "parity_assessed": False,
        "task_input_packet": "task_inputs.json",
        "source_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest()
                          for name, path in frozen_sources.items()},
        "calls": calls,
        "caller_details": details,
        "limitations": [
            "Only CRM-04 and INV-04 API workflows are represented.",
            "All callers are project-authored deterministic code; no separate author or assigned LLM maintained them.",
            "The caller execution limits are engineering caps, not matched study budgets or measured costs.",
            "Server, contracts, simulator, and task oracle are project-authored synthetic fixtures.",
        ],
    }
