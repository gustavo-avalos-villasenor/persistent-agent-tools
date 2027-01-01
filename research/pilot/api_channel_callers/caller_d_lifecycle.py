"""Contract-driven deterministic candidate generation/admission/reuse fixture."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from api_channel_common import INPUTS, execute, rename_identifier, request, run_report

ROOT = Path(__file__).resolve().parent
REGISTRY = ROOT / "runs" / "d_candidate_registry.json"


def digest(value) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def contract_has_required_identifier(contract: dict) -> bool:
    schema = contract["request_schema"]
    identifier = contract["identifier_field"]
    workflow_id = contract["workflow_id"]
    batch_field = {"CRM-04": "records", "INV-04": "updates"}.get(workflow_id)
    if batch_field is None or schema.get("type") != "object":
        return False
    top_properties = schema.get("properties", {})
    if batch_field not in schema.get("required", []):
        return False
    batch_schema = top_properties.get(batch_field, {})
    item_schema = batch_schema.get("items", {})
    item_properties = item_schema.get("properties", {})
    return (
        batch_schema.get("type") == "array"
        and item_schema.get("type") == "object"
        and identifier in item_schema.get("required", [])
        and item_properties.get(identifier, {}).get("type") == "string"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8775")
    parser.add_argument("--scenario", choices=["baseline", "changed", "changed-replay"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if REGISTRY.exists():
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    else:
        registry = {"registry_version": 1, "candidates": {}, "events": []}
    calls, selected = {}, {}
    for workflow_id in ("CRM-04", "INV-04"):
        contract = request(args.base_url, f"/api/v1/workflows/{workflow_id}")["body"]
        schema_hash = digest(contract["request_schema"])
        key = f"{workflow_id}:{contract['api_version']}:{schema_hash}"
        candidate = registry["candidates"].get(key)
        if candidate is None:
            if not contract_has_required_identifier(contract):
                registry["events"].append({"workflow_id": workflow_id, "event": "abstain_invalid_contract"})
                calls[workflow_id] = {"http_status": 422, "body": {"status": "failed", "error": "contract_not_supported"}}
                continue
            candidate = {
                "workflow_id": workflow_id,
                "api_version": contract["api_version"],
                "identifier_field": contract["identifier_field"],
                "request_schema_sha256": schema_hash,
                "input_identifier_field": "customer_id" if workflow_id == "CRM-04" else "sku",
                "minimal_contract_check_passed": True,
                "full_json_schema_validation_performed": False,
                "payload_validation_delegated_to_api_server": True,
            }
            candidate["candidate_sha256"] = digest(candidate)
            registry["candidates"][key] = candidate
            registry["events"].append({"workflow_id": workflow_id, "event": "generate_validate_register",
                                        "candidate_sha256": candidate["candidate_sha256"]})
            action = "generated_registered"
        else:
            action = "exact_contract_reuse"
            registry["events"].append({"workflow_id": workflow_id, "event": action,
                                        "candidate_sha256": candidate["candidate_sha256"]})
        payload = INPUTS["tasks"][workflow_id]["input_payload"]
        payload = rename_identifier(payload, candidate["input_identifier_field"],
                                    candidate["identifier_field"])
        calls[workflow_id] = execute(args.base_url, workflow_id, payload,
                                     candidate["api_version"], candidate["identifier_field"],
                                     f"D-lifecycle-{'changed' if args.scenario == 'changed-replay' else args.scenario}-{workflow_id}")
        selected[workflow_id] = {"action": action, "candidate_sha256": candidate["candidate_sha256"]}
    REGISTRY.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = run_report("D_lifecycle_engineering", args.scenario, calls, {
        "registry_path": "d_candidate_registry.json",
        "registry_sha256": hashlib.sha256(REGISTRY.read_bytes()).hexdigest(),
        "selected_candidates": selected,
        "registry_event_count": len(registry["events"]),
        "generation_method": "deterministic contract-to-field mapping; no LLM",
        "repair_generalization_claim": False,
    }, caller_source=__file__)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v["http_status"] for k, v in calls.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
