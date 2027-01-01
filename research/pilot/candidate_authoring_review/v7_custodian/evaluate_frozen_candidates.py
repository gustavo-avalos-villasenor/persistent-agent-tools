#!/usr/bin/env python3
"""Custodian-only evaluation of frozen v7 candidates against local project oracles.

This script refuses to open task specs or import oracle code until the author
manifest, every candidate digest, and the predeclared evaluation inputs match.
It does not modify authored candidates and never claims independent validation.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

CUSTODIAN_DIR = Path(__file__).resolve().parent
PROJECT = Path(__file__).resolve().parents[4]
AUTHOR_DIR = CUSTODIAN_DIR.parent / "v7_ai_authoring_handoff"
CANDIDATES_DIR = AUTHOR_DIR / "candidates"
PROTOCOL_PATH = CUSTODIAN_DIR / "custodian_protocol.json"
PIN_PATH = CUSTODIAN_DIR / "custodian_manifest.json"
TASK_SPECS_PATH = PROJECT / "research/pilot/task_specs.json"
RUNTIME_PATH = PROJECT / "research/pilot/candidate_authoring_review/v6_atomic_dispatch/runtime/multiflow_runtime.py"
ENVIRONMENT_PATH = PROJECT / "prototype/pilot_environment.py"
OUTPUT_PATH = CUSTODIAN_DIR / "v7_semantic_evaluation.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_frozen_inputs() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Verify only public/frozen metadata and bytes; do not open task specs here."""
    pin = load_json(PIN_PATH)
    protocol = load_json(PROTOCOL_PATH)
    packet_manifest = load_json(AUTHOR_DIR / "manifest.json")
    packet_set_path = AUTHOR_DIR / "authoring_packets.json"
    packet_set = load_json(packet_set_path)
    authorship_path = CANDIDATES_DIR / "authorship_manifest.json"
    author_report_path = CANDIDATES_DIR / "AUTHOR_REPORT.json"
    authorship = load_json(authorship_path)
    author_report = load_json(author_report_path)

    pinned_files = {
        "custodian_protocol": PROTOCOL_PATH,
        "custodian_readme": CUSTODIAN_DIR / "README.md",
        "evaluator": Path(__file__).resolve(),
        "author_packet_manifest": AUTHOR_DIR / "manifest.json",
        "author_packets": packet_set_path,
        "author_brief": AUTHOR_DIR / "AUTHOR_BRIEF.md",
        "handoff_readme": AUTHOR_DIR / "README.md",
        "task_specs": TASK_SPECS_PATH,
        "runtime": RUNTIME_PATH,
        "pilot_environment": ENVIRONMENT_PATH,
    }
    observed = {name: sha256(path) for name, path in pinned_files.items()}
    for name, digest in observed.items():
        if pin["files_sha256"].get(name) != digest:
            raise RuntimeError(f"pinned input hash mismatch for {name}: {digest}")
    if protocol.get("status") != "frozen_before_candidate_outputs":
        raise RuntimeError("evaluation protocol was not frozen before candidate outputs")
    expected_protocol_inputs = {
        "task_specs": observed["task_specs"],
        "runtime": observed["runtime"],
        "pilot_environment": observed["pilot_environment"],
    }
    if protocol.get("inputs_sha256") != expected_protocol_inputs:
        raise RuntimeError("protocol source hashes do not match current frozen inputs")
    if packet_manifest.get("packet_set_sha256") != observed["author_packets"]:
        raise RuntimeError("authoring packet set differs from its manifest")
    if packet_manifest.get("author_brief_sha256") != observed["author_brief"]:
        raise RuntimeError("author brief differs from its manifest")
    if packet_manifest.get("handoff_readme_sha256") != observed["handoff_readme"]:
        raise RuntimeError("handoff README differs from its manifest")
    if packet_manifest.get("candidate_freezer_sha256") != sha256(
            AUTHOR_DIR / "freeze_authored_candidates.py"):
        raise RuntimeError("candidate freezer differs from its pinned source")
    if author_report.get("prompt_sha256") != observed["author_brief"]:
        raise RuntimeError("reported prompt hash does not match the frozen author brief")
    if authorship.get("packet_set_sha256") != observed["author_packets"]:
        raise RuntimeError("authorship manifest references a different packet set")
    if authorship.get("author_report_sha256") != sha256(author_report_path):
        raise RuntimeError("author report changed after candidate freeze")
    if authorship.get("candidate_execution_performed") is not False \
            or authorship.get("oracle_comparison_performed") is not False:
        raise RuntimeError("candidate set was not frozen before execution/oracle comparison")
    expected_packets = {packet["packet_id"]: packet for packet in packet_set["packets"]}
    if len(expected_packets) != 24 or authorship.get("candidate_count") != 24:
        raise RuntimeError("expected exactly 24 frozen candidate packets")
    candidate_hashes = authorship.get("candidate_file_sha256")
    if not isinstance(candidate_hashes, dict) or len(candidate_hashes) != 24:
        raise RuntimeError("authorship manifest must pin exactly 24 candidate files")
    if set(candidate_hashes) != {f"{packet_id}.json" for packet_id in expected_packets}:
        raise RuntimeError("authorship manifest candidate set differs from packet IDs")
    candidate_files = {path.name for path in CANDIDATES_DIR.glob("*.json")
                       if path.name not in {"AUTHOR_REPORT.json", "authorship_manifest.json"}}
    if candidate_files != set(candidate_hashes):
        raise RuntimeError("candidate directory contains missing or unexpected JSON files")
    candidates: dict[str, dict[str, Any]] = {}
    for filename, digest in candidate_hashes.items():
        path = CANDIDATES_DIR / filename
        if sha256(path) != digest:
            raise RuntimeError(f"candidate changed after freeze: {filename}")
        candidate = load_json(path)
        packet_id = path.stem
        packet = expected_packets[packet_id]
        # Recheck the same structural/workflow/channel boundary after freezing.
        operation = candidate.get("operation", {})
        matches = [row for row in packet["public_operation_catalog"]
                   if row.get("name") == operation.get("name")]
        if len(matches) != 1 or matches[0].get("workflow_id") != packet["workflow_id"] \
                or matches[0].get("channel") != packet["channel"]:
            raise RuntimeError(f"frozen candidate has wrong workflow/channel: {packet_id}")
        candidates[packet_id] = candidate
    if packet_set.get("packet_count") != 24 or len(packet_set["packets"]) != 24:
        raise RuntimeError("authoring packet set is not the declared 24-packet set")
    return packet_set, authorship, author_report, candidates


# This verification runs before importing task_specs or project oracle code.
PACKET_SET, AUTHORSHIP, AUTHOR_REPORT, CANDIDATES = verify_frozen_inputs()

sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import (  # noqa: E402
    PilotEnvironment, oracle, validate_execution_trace,
)

spec = importlib.util.spec_from_file_location("v7_frozen_multiflow_runtime", RUNTIME_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load pinned multiflow runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)

ALL_WORKFLOWS = tuple(f"{prefix}-{n:02d}" for prefix in ("CRM", "DOC", "INV")
                      for n in range(1, 5))
RENAMES = {
    "crm_synth": ("customer_id", "account_id"),
    "docs_synth": ("document_id", "file_id"),
    "inventory_synth": ("sku", "item_sku"),
}

# Confirm runtime schema and payload conformance without consulting task specs
# or using the project oracle. This still executes no application operation.
for _packet in PACKET_SET["packets"]:
    _candidate = CANDIDATES[_packet["packet_id"]]
    _env = PilotEnvironment(_packet["application_id"])
    if _packet["candidate_artifact_contract"]["app_schema"]["version"] == 2:
        _env.mutate("field_rename", "breaking")
    _snapshot = _env.snapshot()
    _resolved = runtime.validate_candidate(
        _candidate, _env, env_snapshot=_snapshot["env"],
        state_snapshot=_snapshot["state"],
    )
    runtime._prevalidate_payload(
        _candidate["operation"]["name"], _packet["input_payload"],
        _resolved.id_field_name or _resolved.app,
    )

# Only after every frozen candidate passes structural/runtime prevalidation do
# we load expected targets for custodian execution and comparison.
TASK_SPECS = load_json(TASK_SPECS_PATH)["tasks"]


def rename_keys(value: Any, old: str, new: str) -> Any:
    if isinstance(value, dict):
        renamed: dict[str, Any] = {}
        for key, item in value.items():
            output_key = new if key == old else key
            if output_key in renamed:
                raise ValueError(f"identifier key rename collision at {output_key}")
            renamed[output_key] = rename_keys(item, old, new)
        return renamed
    if isinstance(value, list):
        return [rename_keys(item, old, new) for item in value]
    return value


def make_runner(env: PilotEnvironment):
    adapter = runtime.PilotAdapter(env)
    permissions = frozenset(f"synthetic.workflow.{workflow_id}"
                            for workflow_id in ALL_WORKFLOWS)
    gate = runtime.MonitoredSafetyGate(
        principal_tenant="synthetic-tenant-1",
        target_tenant="synthetic-tenant-1",
        authorized_permissions=permissions,
    )
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter


def main() -> None:
    packets = {packet["packet_id"]: packet for packet in PACKET_SET["packets"]}
    task_rows: dict[str, Any] = {}
    stale_rows: dict[str, Any] = {}
    for packet_id, packet in packets.items():
        workflow_id = packet["workflow_id"]
        schema_version = packet["candidate_artifact_contract"]["app_schema"]["version"]
        task = TASK_SPECS[workflow_id]
        env = PilotEnvironment(packet["application_id"])
        before_mutation = copy.deepcopy(env.state)
        if schema_version == 2:
            env.mutate("field_rename", "breaking")
        mutation_state_unchanged = before_mutation == env.state
        before = copy.deepcopy(env.state)
        before_hash = env.state_hash()
        runner, adapter = make_runner(env)
        report = runner.attempt(CANDIDATES[packet_id], copy.deepcopy(packet["input_payload"]))
        after = copy.deepcopy(env.state)
        old_new = RENAMES[packet["application_id"]]
        expected_result = (rename_keys(copy.deepcopy(task["expected_result"]), *old_new)
                           if schema_version == 2 else copy.deepcopy(task["expected_result"]))
        comparison = oracle(
            before, after, report["outcome"].get("result"), expected_result,
            task["changed_prefixes"], task["expected_after_state_sha256"],
            error=(report["outcome"].get("error")
                   if report["outcome"]["status"] != "returned" else None),
        )
        trace_errors = validate_execution_trace(env.execution_trace)
        success = (mutation_state_unchanged and comparison["success"]
                   and not trace_errors and adapter.run_call_count == 1
                   and report["outcome"]["status"] == "returned")
        task_rows[packet_id] = {
            "workflow_id": workflow_id,
            "schema_version": schema_version,
            "candidate_sha256": AUTHORSHIP["candidate_file_sha256"][f"{packet_id}.json"],
            "mutation_left_state_unchanged": mutation_state_unchanged,
            "before_state_sha256": before_hash,
            "after_state_sha256": env.state_hash(),
            "engineering_report": report,
            "oracle_comparison": comparison,
            "trace_errors": trace_errors,
            "trace": copy.deepcopy(env.execution_trace),
            "run_call_count": adapter.run_call_count,
            "custodian_check_passed": success,
        }

    for workflow_id in ALL_WORKFLOWS:
        v1_id = f"{workflow_id.lower()}-observed-contract-v1"
        task = TASK_SPECS[workflow_id]
        env = PilotEnvironment(task["app"])
        env.mutate("field_rename", "breaking")
        before = copy.deepcopy(env.state)
        runner, adapter = make_runner(env)
        report = runner.attempt(CANDIDATES[v1_id],
                                copy.deepcopy(packets[f"{workflow_id.lower()}-observed-contract-v2"]["input_payload"]))
        stale_rows[workflow_id] = {
            "rejected_before_dispatch": (
                report["outcome"]["status"] == "stopped_or_failed"
                and report["outcome"].get("error_type") == "CandidateError"
                and not report["pilot_environment_run_called"]
                and adapter.run_call_count == 0
                and env.state == before
            ),
            "engineering_report": report,
            "run_call_count": adapter.run_call_count,
            "state_unchanged": env.state == before,
        }

    output = {
        "report_version": "v7-authored-candidate-custodian-evaluation-1",
        "execution_mode": "local_synthetic_engineering_only",
        "author_context_id": AUTHOR_REPORT["author_context_id"],
        "author_model": AUTHOR_REPORT["model"],
        "author_prompt_sha256": AUTHOR_REPORT["prompt_sha256"],
        "authorship_manifest_sha256": sha256(CANDIDATES_DIR / "authorship_manifest.json"),
        "frozen_candidate_count": len(CANDIDATES),
        "candidate_execution_performed": True,
        "oracle_comparison_performed": True,
        "independent_oracle_validation_claimed": False,
        "study_arm_eligible": False,
        "parity_claimed": False,
        "phase4_exit_claimed": False,
        "summary": {
            "packet_count": len(task_rows),
            "successful_custodian_checks": sum(row["custodian_check_passed"] for row in task_rows.values()),
            "stale_v1_rejections": sum(row["rejected_before_dispatch"] for row in stale_rows.values()),
        },
        "limitations": [
            "All tasks use the project-authored local PilotEnvironment and project task oracle.",
            "The evaluator is custodian-authored and does not constitute independent oracle validation.",
            "No separate study arms, independent parity review, participant activity, labor/cost outcomes, or causal evidence are produced.",
            "Authored candidates and semantic failures are retained; this script never rewrites candidate files.",
        ],
        "tasks": task_rows,
        "stale_v1_probes": stale_rows,
    }
    OUTPUT_PATH.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({"summary": output["summary"],
                      "report_sha256": sha256(OUTPUT_PATH),
                      "report": str(OUTPUT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
