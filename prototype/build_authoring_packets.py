"""Build versioned, oracle-free design inputs for registered pilot candidates.

These packets make the AI author's supplied task and observed synthetic schema
reproducible. They do not claim that an autonomous model discovered the schema.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.pilot_environment import PilotEnvironment
from prototype.deterministic_tool_pipeline import (
    OPERATION_CATALOG, OPERATION_CATALOG_VERSION, SUPPORTED_TOP_LEVEL, TASK_PATH,
    load_json, operation_catalog_for_application,
)
TASK_SPECS_PATH = PROJECT_ROOT / "research" / "pilot" / "task_specs.json"
OUTPUT_PATH = ROOT / "candidate_authoring_packets.json"
TASKS = {
    "CRM-01": ("crm_synth", "Create a customer record using the supplied fields.",
               "customer_id", "crm01-create-customer"),
    "CRM-02": ("crm_synth", "Update the city of the identified existing customer.",
               "customer_id", "crm02-update-customer"),
    "DOC-01": ("docs_synth", "Submit the supplied document for the identified owner.",
               "document_id", "docs-submit"),
    "DOC-02": ("docs_synth", "Update the classification of the identified existing document.",
               "document_id", "docs02-update-document"),
}


def _canonical_hash(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_packets() -> dict[str, Any]:
    tasks = load_json(TASK_SPECS_PATH)["tasks"]
    candidate_task_id = load_json(TASK_PATH)["task_id"]
    packets = []
    for workflow_id, (application_id, user_goal, logical_identifier, candidate_stem) in TASKS.items():
        task = tasks[workflow_id]
        for schema_version in (1, 2):
            app = PilotEnvironment(application_id)
            if schema_version == 2:
                app.mutate("field_rename", "breaking")
            identifier_field = app.env["id_field"]
            schema_fields = ([identifier_field, "name", "email", "city", "status"]
                             if application_id == "crm_synth" else
                             [identifier_field, "owner_customer_id", "classification"])
            payload = dict(task["payload"])
            if logical_identifier != identifier_field:
                payload[identifier_field] = payload.pop(logical_identifier)
            packet = {
                "packet_id": f"{workflow_id.lower()}-schema-v{schema_version}",
                "candidate_id": f"{candidate_stem}-v{schema_version}",
                "workflow_id": workflow_id,
                "application_id": application_id,
                "channel": task["channel"],
                "user_goal": user_goal,
                "input_payload": payload,
                "observed_application_schema": {
                    "version": app.env["api_version"],
                    "fields": schema_fields,
                },
                "public_operation_catalog": operation_catalog_for_application(
                    application_id, {"version": app.env["api_version"], "fields": schema_fields}),
                "candidate_artifact_contract": {
                    "encoding": "JSON object; declarative data only; never executable source",
                    "task_id": candidate_task_id,
                    "candidate_id": f"{candidate_stem}-v{schema_version}",
                    "artifact_version": schema_version,
                    "required_top_level_fields": sorted(SUPPORTED_TOP_LEVEL),
                    "application_id": application_id,
                    "app_schema": {"version": app.env["api_version"], "fields": schema_fields},
                    "input_fields_rule": "Must exactly match the selected catalog operation's input_fields.",
                    "operation_rule": "Select one catalog operation and copy its exact name and bindings.",
                    "extra_fields_allowed": False,
                },
                "design_constraints": [
                    "Accept exactly the supplied task inputs needed for this operation.",
                    "Reject unsupported fields and stale application schemas before writing.",
                    "Use only the fixed declarative interpreter operation allowlist.",
                    "Do not infer or receive expected outputs, oracle hashes, changed paths, or mutation labels.",
                ],
                "information_boundary": "synthetic task, effective input, observed schema, public operation catalog, and candidate JSON format; no expected result or oracle",
            }
            packet["packet_sha256"] = _canonical_hash(packet)
            packets.append(packet)
    return {
        "packet_set_version": "candidate-authoring-packets-0.4",
        "task_specs_sha256": hashlib.sha256(TASK_SPECS_PATH.read_bytes()).hexdigest(),
        "candidate_task_sha256": hashlib.sha256(TASK_PATH.read_bytes()).hexdigest(),
        "operation_catalog_version": OPERATION_CATALOG_VERSION,
        "operation_catalog_sha256": _canonical_hash(OPERATION_CATALOG),
        "provenance": "Generated from selected task instructions, observed PilotEnvironment schema fields, versioned operation catalog, and candidate-format contract; no runtime model call is claimed.",
        "packets": packets,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    result = build_packets()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({"output": str(args.output),
                      "packet_count": len(result["packets"]),
                      "packet_ids": [row["packet_id"] for row in result["packets"]],
                      "all_hashes_present": all(row["packet_sha256"] for row in result["packets"])},
                     indent=2))


if __name__ == "__main__":
    main()
