"""Reproducibly verify fail-closed inputs and regenerate the B run artifact."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adapter

PilotEnvironment = adapter.load_simulator()


def clone(value):
    return copy.deepcopy(value)


def recompute(packet):
    packet["task_context_sha256"] = adapter.digest(packet["task_context"])


def env_for(packet, wrong=False):
    wid = packet["task_context"]["workflow_id"]
    app = adapter.SPECS[wid][0]
    return PilotEnvironment("docs_synth" if wrong and app != "docs_synth" else
                            "crm_synth" if wrong else app)


def probe(name, packet, *, wrong_environment=False):
    env = env_for(packet, wrong_environment)
    before = env.state_hash()
    record = adapter.execute(packet, env)
    after = env.state_hash()
    operation_events = [e for e in env.execution_trace if e.get("event_type") == "operation"]
    passed = (not operation_events and before == after and record["execution_trace"] == [])
    return {"case": name, "passed": passed, "operation_event_count": len(operation_events),
            "state_unchanged": before == after, "before_state_sha256": before,
            "after_state_sha256": after, "error": record["error"]}


def main():
    packets = adapter.load_packets()
    cases = []
    p = clone(packets["CRM-01"]); p["task_context"]["input_payload"]["city"] = "Monterrey"
    cases.append(probe("altered_context_digest", p))
    p = clone(packets["CRM-01"]); p["task_context"]["expected_result"] = {"x": 1}; recompute(p)
    cases.append(probe("extra_context_field_recomputed_digest", p))
    p = clone(packets["CRM-01"]); p["task_context"]["input_payload"]["meta"] = {"public_documents": [{"acceptance_label": "hidden"}]}; recompute(p)
    cases.append(probe("nested_forbidden_context_key_recomputed_digest", p))
    p = clone(packets["CRM-01"]); p["extra_packet_field"] = True
    cases.append(probe("extra_packet_field", p))
    p = clone(packets["CRM-01"]); p["task_context"]["baseline_fixture"]["sha256"] = "0" * 64; recompute(p)
    cases.append(probe("wrong_fixture_hash", p))
    p = clone(packets["CRM-01"]); p["task_context"]["application_version"] = "crm-synth-9.9"; recompute(p)
    cases.append(probe("wrong_application_version", p))
    p = clone(packets["CRM-04"])
    cases.append(probe("wrong_environment_application", p, wrong_environment=True))
    p = clone(packets["CRM-04"]); p["task_context"]["input_payload"]["records"][0]["extra"] = "x"; recompute(p)
    cases.append(probe("crm04_malformed_batch_row", p))
    p = clone(packets["CRM-04"]); p["task_context"]["input_payload"]["records"][1]["customer_id"] = p["task_context"]["input_payload"]["records"][0]["customer_id"]; recompute(p)
    cases.append(probe("crm04_duplicate_ids", p))
    p = clone(packets["INV-04"]); p["task_context"]["input_payload"]["updates"][0]["quantity"] = True; recompute(p)
    cases.append(probe("inv04_malformed_batch_row", p))
    p = clone(packets["INV-04"]); p["task_context"]["input_payload"]["updates"].append(clone(p["task_context"]["input_payload"]["updates"][0])); recompute(p)
    cases.append(probe("inv04_duplicate_ids", p))
    p = clone(packets["CRM-01"]); p["budget_configuration"]["compute_budget"] = 1
    cases.append(probe("non_null_budget", p))
    if not all(c["passed"] for c in cases):
        raise SystemExit("negative/no-write verification failed")
    report = {"verification": "passed", "report_type": "no_write_validation", "cases": cases,
              "packet_file_sha256": adapter.file_hash(adapter.PACKETS),
              "simulator_source_sha256": adapter.file_hash(adapter.SIMULATOR),
              "adapter_source_sha256": adapter.implementation_hash()}
    (HERE / "negative_no_write_report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    records = []
    for wid in sorted(packets):
        packet = packets[wid]
        app = adapter.SPECS[wid][0]
        env = PilotEnvironment(app)
        record = adapter.execute(packet, env, adapter.PACKETS)
        if record["error"] is not None or len(record["execution_trace"]) != 1 or record["execution_trace"][0].get("event_type") != "operation":
            raise SystemExit(f"unexpected run outcome for {wid}")
        records.append(record)
    (HERE / "fixed_b_v1_run.jsonl").write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records), encoding="utf-8")
    # Synthetic engineering-only functional failure under the actual breaking
    # field-rename mutation. The adapter dispatches the unchanged baseline request.
    p = clone(packets["CRM-04"])
    env = PilotEnvironment("crm_synth")
    env.mutate("field_rename", "breaking")
    before = env.state_hash()
    failed = adapter.execute(p, env)
    after = env.state_hash()
    functional = {"report_type": "synthetic_engineering_only_functional_field_rename_failure",
                  "mutation": "field_rename", "workflow_id": "CRM-04",
                  "description": "Baseline CRM-04 packet rejected by a breaking functional field-rename mutation; application state remains unchanged.",
                  "study_stage": "engineering_smoke", "assigned_arm": "test_double",
                  "execution_mode": "preparation_packet_engineering_only",
                  "claim_eligible_as_arm_result": False,
                  "failure_event": failed["execution_trace"], "error": failed["error"],
                  "before_state_sha256": before, "after_state_sha256": after,
                  "state_unchanged": before == after}
    if (failed["error"] is None or not any(e.get("event_type") == "operation" and e.get("outcome") == "failed" for e in failed["execution_trace"])
            or before != after):
        raise SystemExit("field-rename functional failure probe did not fail safely")
    (HERE / "synthetic_field_rename_failure.json").write_text(json.dumps(functional, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"negative_report": str(HERE / "negative_no_write_report.json"),
                      "runs": len(records), "negative_cases": len(cases)}, sort_keys=True))

if __name__ == "__main__":
    main()
