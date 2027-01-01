#!/usr/bin/env python3
"""Custodian-only registration/reuse/repair replay over frozen v8 outputs."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
RUN_DIR = ROOT / "run_v9_2"
RUN_DIR.mkdir(exist_ok=True)
PROJECT = Path(__file__).resolve().parents[4]
V8 = ROOT.parent / "v8_sequential_repair"
S1 = V8 / "stage1_baseline"
S2 = V8 / "stage2_repair"
TASKS_PATH = PROJECT / "research/pilot/task_specs.json"
RUNTIME_PATH = PROJECT / "research/pilot/candidate_authoring_review/v6_atomic_dispatch/runtime/multiflow_runtime.py"
ENV_PATH = PROJECT / "prototype/pilot_environment.py"
PIN_PATH = ROOT / "custodian_manifest_v9_2.json"
REGISTRY_PATH = RUN_DIR / "registry.json"
REPORT_PATH = RUN_DIR / "lifecycle_report.json"
WORKFLOWS = tuple(f"{app}-{i:02d}" for app in ("CRM", "DOC", "INV") for i in range(1, 5))
RENAMES = {"crm_synth": ("customer_id", "account_id"),
           "docs_synth": ("document_id", "file_id"),
           "inventory_synth": ("sku", "item_sku")}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_pins_and_authorship() -> tuple[dict, dict, dict, dict, dict]:
    pin = read(PIN_PATH)
    if pin.get("status") != "frozen_before_registry_execution":
        raise RuntimeError("v9 custodian manifest was not frozen before registry execution")
    paths = {
        "protocol": ROOT / "custodian_protocol.json",
        "readme": ROOT / "README.md",
        "runner": Path(__file__).resolve(),
        "v8_protocol": V8 / "custodian_protocol.json",
        "v8_manifest": V8 / "custodian_manifest.json",
        "v8_evaluator": V8 / "evaluate_frozen_stages.py",
        "v8_evaluation": V8 / "v8_sequential_evaluation.json",
        "task_specs": TASKS_PATH,
        "runtime": RUNTIME_PATH,
        "pilot_environment": ENV_PATH,
    }
    for stage_name, stage in (("stage1", S1), ("stage2", S2)):
        paths[f"{stage_name}_packet_set"] = stage / "authoring_packets.json"
        paths[f"{stage_name}_brief"] = stage / "AUTHOR_BRIEF.md"
        paths[f"{stage_name}_manifest"] = stage / "manifest.json"
        paths[f"{stage_name}_author_report"] = stage / "candidates/AUTHOR_REPORT.json"
        paths[f"{stage_name}_authorship_manifest"] = stage / "candidates/authorship_manifest.json"
        auth = read(paths[f"{stage_name}_authorship_manifest"])
        for filename in auth.get("candidate_file_sha256", {}):
            paths[f"{stage_name}_candidate_{filename}"] = stage / "candidates" / filename
    stage1_auth = read(S1 / "candidates/authorship_manifest.json")
    for filename in stage1_auth.get("candidate_file_sha256", {}):
        paths[f"stage2_preserved_parent_{filename}"] = S2 / "prior_candidates" / filename
    observed = {name: sha(path) for name, path in paths.items()}
    expected_files = {name: value for name, value in pin.get("files_sha256", {}).items()
                      if name in observed}
    observed_manifest_files = {name: value for name, value in observed.items()
                               if name not in {"attempt_history", "prior_v9_manifest"}}
    if observed_manifest_files != expected_files or not {"attempt_history", "prior_v9_manifest"}.issubset(pin.get("files_sha256", {})):
        mismatches = {name: {"expected": pin.get("files_sha256", {}).get(name),
                             "observed": value}
                      for name, value in observed_manifest_files.items()
                      if pin.get("files_sha256", {}).get(name) != value}
        raise RuntimeError("frozen v9 input hash mismatch: " + json.dumps(mismatches, sort_keys=True))

    stage_data = []
    for expected_stage, stage in (("baseline_v1", S1), ("repair_v2", S2)):
        packets = read(stage / "authoring_packets.json")
        manifest = read(stage / "candidates/authorship_manifest.json")
        author_report = read(stage / "candidates/AUTHOR_REPORT.json")
        packet_manifest = read(stage / "manifest.json")
        if manifest.get("stage") != expected_stage or manifest.get("candidate_count") != 12:
            raise RuntimeError(f"incomplete v8 authorship freeze: {expected_stage}")
        if manifest.get("candidate_execution_performed") is not False or manifest.get("oracle_comparison_performed") is not False:
            raise RuntimeError(f"v8 author outputs were not frozen before evaluation: {expected_stage}")
        if manifest.get("packet_set_sha256") != sha(stage / "authoring_packets.json"):
            raise RuntimeError(f"v8 packet set changed: {expected_stage}")
        if manifest.get("author_brief_sha256") != sha(stage / "AUTHOR_BRIEF.md"):
            raise RuntimeError(f"v8 author brief changed: {expected_stage}")
        if manifest.get("author_report_sha256") != sha(stage / "candidates/AUTHOR_REPORT.json"):
            raise RuntimeError(f"v8 author report changed after freeze: {expected_stage}")
        if author_report.get("prompt_sha256") != sha(stage / "AUTHOR_BRIEF.md"):
            raise RuntimeError(f"v8 prompt hash mismatch: {expected_stage}")
        if packet_manifest.get("packet_set_sha256") != sha(stage / "authoring_packets.json"):
            raise RuntimeError(f"v8 packet manifest mismatch: {expected_stage}")
        if packet_manifest.get("author_brief_sha256") != sha(stage / "AUTHOR_BRIEF.md"):
            raise RuntimeError(f"v8 brief manifest mismatch: {expected_stage}")
        packet_by_id = {p["packet_id"]: p for p in packets.get("packets", [])}
        candidates = {}
        hashes = manifest.get("candidate_file_sha256", {})
        if len(packet_by_id) != 12 or len(hashes) != 12:
            raise RuntimeError(f"v8 candidate set is incomplete: {expected_stage}")
        for filename, expected_hash in hashes.items():
            candidate_path = stage / "candidates" / filename
            if sha(candidate_path) != expected_hash:
                raise RuntimeError(f"v8 candidate hash mismatch: {filename}")
            candidates[candidate_path.stem] = read(candidate_path)
        stage_data.append((packets, manifest, author_report, packet_by_id, candidates))

    (p1, m1, r1, packets1, candidates1), (p2, m2, r2, packets2, candidates2) = stage_data
    if r1.get("author_context_id") != r2.get("author_context_id"):
        raise RuntimeError("v8 reports do not identify the same author context")
    if r2.get("parent_authorship_manifest_sha256") != sha(S1 / "candidates/authorship_manifest.json"):
        raise RuntimeError("v8 repair report does not link to the frozen baseline")
    # Parent hashes belong to the public Stage 2 handoff manifest, not the
    # post-authoring candidate freeze manifest.
    parent_hashes = read(S2 / "manifest.json").get("parent_candidate_file_sha256", {})
    for filename, parent_digest in m1["candidate_file_sha256"].items():
        prior_copy = S2 / "prior_candidates" / filename
        if parent_hashes.get(filename) != parent_digest or sha(prior_copy) != parent_digest:
            raise RuntimeError(f"v8 repair handoff did not preserve prior candidate: {filename}")
    if len(read(V8 / "v8_sequential_evaluation.json").get("tasks", {})) == 0:
        # The historical v8 report uses baseline_tasks/repair_tasks keys; check
        # their counts explicitly below without depending on one field name.
        prior_eval = read(V8 / "v8_sequential_evaluation.json")
        if len(prior_eval.get("baseline_tasks", {})) != 12 or len(prior_eval.get("repair_tasks", {})) != 12:
            raise RuntimeError("v8 custodian result does not cover both 12-task stages")
    return p1, m1, r1, candidates1, {"packets": p2, "manifest": m2, "report": r2,
                                      "candidates": candidates2, "packet_by_id": packets2,
                                      "author_context_id": r1["author_context_id"]}


if REGISTRY_PATH.exists() or REPORT_PATH.exists():
    raise SystemExit("refusing to overwrite existing v9 registry/report; preserve prior outputs")

PACKET1, MANIFEST1, AUTHOR1, CANDIDATES1, STAGE2 = verify_pins_and_authorship()

# Task specifications and project oracle are loaded only after the full v8 and
# v9 byte pins and both authoring freezes have been verified.
sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import (  # noqa: E402
    PilotEnvironment, oracle, validate_execution_trace,
)

spec = importlib.util.spec_from_file_location("v9_registered_multiflow_runtime", RUNTIME_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load pinned v6 runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)
TASKS = read(TASKS_PATH)["tasks"]


class PersistentRegistry:
    """Atomic append-only candidate registry keyed by exact workflow contract."""
    def __init__(self, path: Path):
        self.path = path
        if path.exists():
            raise RuntimeError("registry already exists")
        self._write({"registry_version": 1, "candidates": [],
                     "active_by_contract": {}, "audit": []})

    def _read(self) -> dict[str, Any]:
        return read(self.path)

    def _write(self, value: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                       encoding="utf-8")
        os.replace(tmp, self.path)

    @staticmethod
    def contract_key(candidate: dict[str, Any], workflow_id: str) -> str:
        contract = {"workflow_id": workflow_id,
                    "task_id": candidate["task_id"],
                    "application_id": candidate["application_id"],
                    "app_schema": candidate["app_schema"],
                    "input_fields": candidate["input_fields"],
                    "operation": candidate["operation"]}
        return hashlib.sha256(canonical(contract)).hexdigest()

    def resolve(self, workflow_id: str, observed_schema: dict[str, Any],
                application_id: str) -> dict[str, Any]:
        state = self._read()
        key = None
        for row in state["candidates"]:
            c = row["candidate"]
            if row["workflow_id"] == workflow_id and c["application_id"] == application_id and c["app_schema"] == observed_schema:
                key = row["contract_key"]
                break
        if key is None:
            raise ValueError("no registered candidate matches observed workflow and full schema")
        candidate_id = state["active_by_contract"].get(key)
        row = next((r for r in state["candidates"]
                    if r["candidate"]["candidate_id"] == candidate_id), None)
        if row is None or digest(row["candidate"]) != row["candidate_sha256"]:
            raise ValueError("registry candidate is missing or its digest changed")
        return copy.deepcopy(row["candidate"])

    def promote(self, candidate: dict[str, Any], evidence: dict[str, Any],
                source_stage: str, workflow_id: str) -> dict[str, Any]:
        if not evidence["passed"]:
            return {"status": "rejected", "candidate_id": candidate["candidate_id"],
                    "candidate_sha256": digest(candidate), "evidence": evidence}
        candidate_sha = digest(candidate)
        evidence_sha = digest(evidence)
        contract_key = self.contract_key(candidate, workflow_id)
        state = self._read()
        existing = next((r for r in state["candidates"]
                         if r["candidate"]["candidate_id"] == candidate["candidate_id"]), None)
        if existing:
            if existing["candidate_sha256"] != candidate_sha:
                raise ValueError("candidate ID collision with different bytes")
            raise ValueError("candidate already present; promotion is not silently repeated")
        row = {"candidate": candidate, "candidate_sha256": candidate_sha,
               "evidence_sha256": evidence_sha, "validation_evidence": evidence,
               "source_stage": source_stage, "workflow_id": workflow_id,
               "contract_key": contract_key}
        state["candidates"].append(row)
        state["active_by_contract"][contract_key] = candidate["candidate_id"]
        state["audit"].append({"event": "promote_after_custodian_validation",
                               "candidate_id": candidate["candidate_id"],
                               "candidate_sha256": candidate_sha,
                               "evidence_sha256": evidence_sha,
                               "source_stage": source_stage,
                               "contract_key": contract_key})
        self._write(state)
        return {"status": "promoted", "candidate_id": candidate["candidate_id"],
                "candidate_sha256": candidate_sha, "evidence_sha256": evidence_sha,
                "contract_key": contract_key}


def new_environment(app: str, schema_version: int) -> PilotEnvironment:
    env = PilotEnvironment(app)
    if schema_version == 2:
        env.mutate("field_rename", "breaking")
    return env


def runner_for(env: PilotEnvironment):
    adapter = runtime.PilotAdapter(env)
    gate = runtime.MonitoredSafetyGate(
        principal_tenant="synthetic-tenant-1", target_tenant="synthetic-tenant-1",
        authorized_permissions=frozenset(f"synthetic.workflow.{w}" for w in WORKFLOWS))
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter


def observed_schema(env: PilotEnvironment) -> dict[str, Any]:
    snap = env.snapshot()
    adapter = runtime.PilotAdapter(env)
    # v6 PilotAdapter wraps the application adapter; expose app identity through
    # the wrapper expected by observe_app_schema's Adapter protocol.
    adapter.app_id = env.app_id
    return runtime.observe_app_schema(adapter, env_snapshot=snap["env"],
                                      state_snapshot=snap["state"])


def execute_once(env: PilotEnvironment, candidate: dict[str, Any], workflow_id: str,
                 payload: dict[str, Any], schema_version: int) -> dict[str, Any]:
    task = TASKS[workflow_id]
    if task["app"] != candidate["application_id"]:
        raise ValueError("candidate application does not match frozen workflow task")
    before = copy.deepcopy(env.state)
    before_hash = env.state_hash()
    runner, adapter = runner_for(env)
    start = time.perf_counter()
    report = runner.attempt(candidate, copy.deepcopy(payload))
    elapsed = time.perf_counter() - start
    expected = copy.deepcopy(task["expected_result"])
    changed_prefixes = copy.deepcopy(task["changed_prefixes"])
    if schema_version == 2:
        old, new = RENAMES[task["app"]]
        expected = rename_keys(expected, old, new)
        changed_prefixes = [prefix.replace(old, new) for prefix in changed_prefixes]
    comparison = oracle(before, copy.deepcopy(env.state), report["outcome"].get("result"),
                        expected, changed_prefixes, task["expected_after_state_sha256"],
                        error=(report["outcome"].get("error")
                               if report["outcome"]["status"] != "returned" else None))
    trace_errors = validate_execution_trace(env.execution_trace)
    safety = report.get("safety_decision")
    passed = (report["outcome"]["status"] == "returned" and comparison["success"]
              and adapter.run_call_count == 1 and not trace_errors
              and isinstance(safety, dict) and safety.get("action") == "allow")
    return {"candidate_sha256": digest(candidate), "before_state_sha256": before_hash,
            "after_state_sha256": env.state_hash(), "engineering_report": report,
            "oracle_comparison": comparison, "trace_errors": trace_errors,
            "trace": copy.deepcopy(env.execution_trace), "run_call_count": adapter.run_call_count,
            "coordinator_wall_seconds": elapsed, "passed": passed}


def rename_keys(value: Any, old: str, new: str) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            output_key = new if key == old else key
            if output_key in result:
                raise ValueError("identifier key rename collision")
            result[output_key] = rename_keys(item, old, new)
        return result
    if isinstance(value, list):
        return [rename_keys(item, old, new) for item in value]
    return value


def attempt_row(env: PilotEnvironment, candidate: dict[str, Any],
                payload: dict[str, Any]) -> tuple[dict[str, Any], Any]:
    before = copy.deepcopy(env.state)
    trace_length_before = len(env.execution_trace)
    runner, adapter = runner_for(env)
    report = runner.attempt(candidate, copy.deepcopy(payload))
    row = {"report": report, "run_call_count": adapter.run_call_count,
           "state_unchanged": env.state == before,
           "trace_event_count": len(env.execution_trace),
           "trace_unchanged": len(env.execution_trace) == trace_length_before}
    return row, adapter


def main() -> None:
    registry = PersistentRegistry(REGISTRY_PATH)
    baseline = {}
    reuse = {}
    for packet in PACKET1["packets"]:
        pid, workflow, app = packet["packet_id"], packet["workflow_id"], packet["application_id"]
        candidate = CANDIDATES1[pid]
        env = new_environment(app, 1)
        validation = execute_once(env, candidate, workflow, packet["input_payload"], 1)
        promotion = registry.promote(candidate, validation, "stage1_baseline_v1", workflow)
        baseline[workflow] = {"validation": validation, "promotion": promotion}
        selected_schema = observed_schema(new_environment(app, 1))
        selected = registry.resolve(workflow, selected_schema, app)
        reuse_env = new_environment(app, 1)
        replay = execute_once(reuse_env, selected, workflow, packet["input_payload"], 1)
        reuse[workflow] = {"candidate_id": selected["candidate_id"], "replay": replay,
                           "exact_candidate_digest_match": digest(selected) == digest(candidate)}

    stale = {}
    drift = {}
    repair = {}
    for packet2 in STAGE2["packets"]["packets"]:
        pid, workflow, app = packet2["packet_id"], packet2["workflow_id"], packet2["application_id"]
        candidate_v1 = CANDIDATES1[f"{workflow.lower()}-observed-contract-v1"]
        candidate_v2 = STAGE2["candidates"][pid]
        v2env = new_environment(app, 2)
        schema_v2 = observed_schema(v2env)
        try:
            registry.resolve(workflow, schema_v2, app)
            no_registered_match = False
        except ValueError:
            no_registered_match = True
        stale_env = new_environment(app, 2)
        stale_attempt, stale_adapter = attempt_row(
            stale_env, candidate_v1, packet2["input_payload"])
        stale_ok = (stale_attempt["report"]["outcome"].get("error_type") == "CandidateError"
                    and not stale_attempt["report"]["pilot_environment_run_called"]
                    and stale_adapter.run_call_count == 0 and stale_attempt["state_unchanged"]
                    and stale_attempt["trace_unchanged"])
        stale[workflow] = {"no_v2_registry_match_before_repair": no_registered_match,
                           "stale_candidate_rejected_pre_dispatch": stale_ok,
                           **stale_attempt}
        drift[workflow] = {"event": "observed_schema_contract_change",
                           "prior_candidate_id": candidate_v1["candidate_id"],
                           "prior_contract_key": registry.contract_key(candidate_v1, workflow),
                           "observed_schema": schema_v2,
                           "repair_artifact_source": "frozen_v8_stage2_same_reported_author_context"}

        validation_env = new_environment(app, 2)
        old_id, new_id = RENAMES[app]
        payload_v2 = rename_keys(packet2["input_payload"], old_id, new_id)
        validation = execute_once(validation_env, candidate_v2, workflow,
                                  payload_v2, 2)
        promotion = registry.promote(candidate_v2, validation, "stage2_repair_v2", workflow)
        selected = registry.resolve(workflow, schema_v2, app)
        replay_env = new_environment(app, 2)
        replay = execute_once(replay_env, selected, workflow, payload_v2, 2)
        repair[workflow] = {"validation": validation, "promotion": promotion,
                            "selected_candidate_id": selected["candidate_id"],
                            "registry_replay": replay,
                            "exact_candidate_digest_match": digest(selected) == digest(candidate_v2)}

    state = registry._read()
    summary = {
        "baseline_validation_passes": sum(x["validation"]["passed"] for x in baseline.values()),
        "baseline_registered": sum(x["promotion"]["status"] == "promoted" for x in baseline.values()),
        "baseline_registry_replays_passed": sum(x["replay"]["passed"] for x in reuse.values()),
        "schema_drift_unmatched_before_repair": sum(x["no_v2_registry_match_before_repair"] for x in stale.values()),
        "stale_v1_rejected_before_dispatch": sum(x["stale_candidate_rejected_pre_dispatch"] for x in stale.values()),
        "repair_validation_passes": sum(x["validation"]["passed"] for x in repair.values()),
        "repair_candidates_registered": sum(x["promotion"]["status"] == "promoted" for x in repair.values()),
        "repair_registry_replays_passed": sum(x["registry_replay"]["passed"] for x in repair.values()),
        "registry_candidate_versions": len(state["candidates"]),
        "registry_contracts": len(state["active_by_contract"]),
        "registry_audit_events": len(state["audit"]),
    }
    result = {
        "report_version": "v9-registered-lifecycle-engineering-1",
        "execution_mode": "custodian_local_synthetic_engineering_only",
        "v8_author_context_id": STAGE2["author_context_id"],
        "protocol_sha256": sha(ROOT / "custodian_protocol.json"),
        "custodian_manifest_sha256": sha(PIN_PATH),
        "registry_sha256": sha(REGISTRY_PATH),
        "summary": summary,
        "stages": {"baseline_v1_validation_and_admission": baseline,
                   "baseline_v1_registry_reuse": reuse,
                   "schema_drift_and_stale_v1": stale,
                   "schema_change_observations": drift,
                   "repair_v2_validation_registration_reuse": repair},
        "measurement_boundary": {
            "coordinator_wall_times_recorded": True,
            "author_model": AUTHOR1.get("model"),
            "authoring_duration_seconds": AUTHOR1.get("authoring_duration_seconds"),
            "author_input_tokens": AUTHOR1.get("input_tokens"),
            "author_output_tokens": AUTHOR1.get("output_tokens"),
            "human_labor_minutes": None,
            "model_api_cost": None,
            "interpretation": "Coordinator timing is synthetic software replay time; it is not authoring, human effort, or TCO."
        },
        "claims": {"independent_validation": False, "study_arm_eligible": False,
                   "parity_claimed": False, "phase4_exit_claimed": False,
                   "runtime_llm_authoring_call": False},
        "limitations": [
            "The authoring worker is external; coordinator does not invoke an LLM.",
            "Project-authored runtime, simulator, and oracle; no independent validity claim.",
            "Schema changes are synthetic known identifier renames; candidates reproduce fixed v4/v5 mappings.",
            "Fresh fixtures isolate per-schema task comparisons; this is not continuity of live application records.",
            "No human labor, model/API cost, external service, study arm, parity, participant, or causal evidence."
        ]
    }
    REPORT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(json.dumps({"summary": summary, "registry": str(REGISTRY_PATH),
                      "report": str(REPORT_PATH), "report_sha256": sha(REPORT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
