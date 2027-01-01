#!/usr/bin/env python3
"""Custodian replay for v8, only after both sequential authoring freezes."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PROJECT = Path(__file__).resolve().parents[4]
STAGE1 = ROOT / "stage1_baseline"
STAGE2 = ROOT / "stage2_repair"
TASKS_PATH = PROJECT / "research/pilot/task_specs.json"
RUNTIME_PATH = PROJECT / "research/pilot/candidate_authoring_review/v6_atomic_dispatch/runtime/multiflow_runtime.py"
ENV_PATH = PROJECT / "prototype/pilot_environment.py"
OUT = ROOT / "v8_sequential_evaluation.json"
RENAMES = {"crm_synth": ("customer_id", "account_id"),
           "docs_synth": ("document_id", "file_id"),
           "inventory_synth": ("sku", "item_sku")}
WORKFLOWS = tuple(f"{app}-{i:02d}" for app in ("CRM", "DOC", "INV") for i in range(1, 5))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


PIN = read(ROOT / "custodian_manifest.json")
if PIN.get("status") != "frozen_before_stage1_author_outputs":
    raise RuntimeError("custodian protocol was not frozen before Stage 1")
PIN_PATHS = {
    "protocol": ROOT / "custodian_protocol.json",
    "readme": ROOT / "README.md",
    "evaluator": Path(__file__).resolve(),
    "stage1_builder": ROOT / "prepare_stage1.py",
    "stage2_builder": ROOT / "prepare_stage2.py",
    "freezer": ROOT / "freeze_stage_candidates.py",
    "stage1_packets": STAGE1 / "authoring_packets.json",
    "stage1_brief": STAGE1 / "AUTHOR_BRIEF.md",
    "stage1_manifest": STAGE1 / "manifest.json",
    "source_v7_packets": ROOT.parent / "v7_ai_authoring_handoff/authoring_packets.json",
    "source_v7_manifest": ROOT.parent / "v7_ai_authoring_handoff/manifest.json",
    "task_specs": TASKS_PATH,
    "runtime": RUNTIME_PATH,
    "pilot_environment": ENV_PATH,
}
for name, path in PIN_PATHS.items():
    if PIN["files_sha256"].get(name) != sha(path):
        raise RuntimeError(f"pre-output custodian hash mismatch: {name}")
for family, dirname in (("v4", "v4_engineering_replay"), ("v5", "v5_v2_schema_candidates")):
    refdir = ROOT.parent / dirname
    observed = {p.name: sha(p) for p in sorted(refdir.glob("*.json"))}
    if observed != PIN["equivalence_reference_files_sha256"].get(family):
        raise RuntimeError(f"historical equivalence references changed: {family}")


def frozen_stage(stage_dir: Path, expected_stage: str) -> tuple[dict, dict, dict, dict]:
    packets_path, brief_path = stage_dir / "authoring_packets.json", stage_dir / "AUTHOR_BRIEF.md"
    packet_manifest = read(stage_dir / "manifest.json")
    packet_set = read(packets_path)
    cdir = stage_dir / "candidates"
    authorship = read(cdir / "authorship_manifest.json")
    report = read(cdir / "AUTHOR_REPORT.json")
    if authorship.get("stage") != expected_stage or authorship.get("candidate_count") != 12:
        raise RuntimeError(f"incomplete or wrong freeze for {expected_stage}")
    if authorship.get("candidate_execution_performed") is not False or authorship.get("oracle_comparison_performed") is not False:
        raise RuntimeError("candidate set was not frozen before execution/oracle comparison")
    if packet_manifest.get("packet_set_sha256") != sha(packets_path) or packet_manifest.get("author_brief_sha256") != sha(brief_path):
        raise RuntimeError("public packet/brief differs from its input manifest")
    if authorship.get("packet_set_sha256") != sha(packets_path) or authorship.get("author_brief_sha256") != sha(brief_path):
        raise RuntimeError("authorship freeze references changed inputs")
    if authorship.get("author_report_sha256") != sha(cdir / "AUTHOR_REPORT.json"):
        raise RuntimeError("author report changed after freeze")
    if report.get("prompt_sha256") != sha(brief_path):
        raise RuntimeError("prompt hash mismatch")
    packets = {p["packet_id"]: p for p in packet_set["packets"]}
    hashes = authorship.get("candidate_file_sha256", {})
    if len(packets) != 12 or len(hashes) != 12 or set(hashes) != {f"{p}.json" for p in packets}:
        raise RuntimeError("candidate set does not exactly cover 12 packets")
    candidates = {}
    for filename, digest in hashes.items():
        path = cdir / filename
        if sha(path) != digest:
            raise RuntimeError(f"candidate changed after freeze: {filename}")
        candidates[path.stem] = read(path)
    return packet_set, authorship, report, candidates


def rename(value: Any, old: str, new: str) -> Any:
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            out_key = new if key == old else key
            if out_key in result:
                raise ValueError(f"key collision while renaming {old}")
            result[out_key] = rename(item, old, new)
        return result
    if isinstance(value, list):
        return [rename(item, old, new) for item in value]
    return value


def normalized(value: Any) -> Any:
    obj = copy.deepcopy(value)
    if isinstance(obj, dict):
        obj.pop("candidate_id", None)
    return obj


S1, M1, R1, C1 = frozen_stage(STAGE1, "baseline_v1")
S2, M2, R2, C2 = frozen_stage(STAGE2, "repair_v2")
if R1.get("author_context_id") != R2.get("author_context_id"):
    raise RuntimeError("stage reports do not identify the same author context")
if R2.get("parent_authorship_manifest_sha256") != sha(STAGE1 / "candidates/authorship_manifest.json"):
    raise RuntimeError("stage 2 does not link the frozen stage 1 manifest")
if R2.get("observed_change_description") is None:
    raise RuntimeError("stage 2 report omits observed change description")
if S1["packet_set_version"] != "v8-sequential-stage1-baseline-only" or S2["packet_set_version"] != "v8-sequential-stage2-repair":
    raise RuntimeError("unexpected stage packet sets")

# All author outputs and public inputs are verified before task specs/oracle import.
sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle, validate_execution_trace  # noqa: E402

spec = importlib.util.spec_from_file_location("v8_frozen_runtime", RUNTIME_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)
tasks = read(TASKS_PATH)["tasks"]


def runner_for(env: PilotEnvironment):
    adapter = runtime.PilotAdapter(env)
    gate = runtime.MonitoredSafetyGate(
        principal_tenant="synthetic-tenant-1", target_tenant="synthetic-tenant-1",
        authorized_permissions=frozenset(f"synthetic.workflow.{w}" for w in WORKFLOWS))
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter


def run_set(stage_set: dict, authorship: dict, candidates: dict, version: int) -> dict:
    rows = {}
    for packet in stage_set["packets"]:
        pid, workflow, app = packet["packet_id"], packet["workflow_id"], packet["application_id"]
        task = tasks[workflow]
        env = PilotEnvironment(app)
        if version == 2:
            env.mutate("field_rename", "breaking")
        before, before_hash = copy.deepcopy(env.state), env.state_hash()
        runner, adapter = runner_for(env)
        report = runner.attempt(candidates[pid], copy.deepcopy(packet["input_payload"]))
        old, new = RENAMES[app]
        expected = rename(copy.deepcopy(task["expected_result"]), old, new) if version == 2 else copy.deepcopy(task["expected_result"])
        comparison = oracle(before, copy.deepcopy(env.state), report["outcome"].get("result"), expected,
                            task["changed_prefixes"], task["expected_after_state_sha256"],
                            error=report["outcome"].get("error") if report["outcome"]["status"] != "returned" else None)
        trace_errors = validate_execution_trace(env.execution_trace)
        passed = (report["outcome"]["status"] == "returned" and comparison["success"]
                  and adapter.run_call_count == 1 and not trace_errors)
        rows[pid] = {"workflow_id": workflow, "schema_version": version,
                     "candidate_sha256": authorship["candidate_file_sha256"][f"{pid}.json"],
                     "before_state_sha256": before_hash, "after_state_sha256": env.state_hash(),
                     "outcome": report["outcome"], "oracle_comparison": comparison,
                     "run_call_count": adapter.run_call_count, "trace_errors": trace_errors,
                     "trace": copy.deepcopy(env.execution_trace), "passed": passed}
    return rows


baseline_rows = run_set(S1, M1, C1, 1)
repair_rows = run_set(S2, M2, C2, 2)
stale = {}
for workflow in WORKFLOWS:
    pid = f"{workflow.lower()}-observed-contract-v1"
    v2pid = f"{workflow.lower()}-observed-contract-v2"
    task = tasks[workflow]
    env = PilotEnvironment(task["app"])
    env.mutate("field_rename", "breaking")
    before = copy.deepcopy(env.state)
    runner, adapter = runner_for(env)
    report = runner.attempt(C1[pid], copy.deepcopy(next(p for p in S2["packets"] if p["packet_id"] == v2pid)["input_payload"]))
    stale[workflow] = {"rejected_before_dispatch": report["outcome"].get("error_type") == "CandidateError"
                       and not report["pilot_environment_run_called"] and adapter.run_call_count == 0
                       and env.state == before, "report": report, "run_call_count": adapter.run_call_count}

# Compare the authored operation structures with historical fixed-catalog candidates.
v4 = STAGE1.parents[1] / "v4_engineering_replay"
v5 = STAGE1.parents[1] / "v5_v2_schema_candidates"
equivalence = {"stage1_vs_v4": {}, "stage2_vs_v5": {}}
for pid, candidate in C1.items():
    old_path = v4 / f"{pid.split('-observed-')[0].upper()}.json"
    if old_path.exists():
        equivalence["stage1_vs_v4"][pid] = normalized(candidate) == normalized(read(old_path))
for pid, candidate in C2.items():
    old_path = v5 / f"{pid.split('-observed-')[0].upper()}.json"
    if old_path.exists():
        equivalence["stage2_vs_v5"][pid] = normalized(candidate) == normalized(read(old_path))

result = {
    "report_version": "v8-sequential-repair-evaluation-1",
    "execution_mode": "local_synthetic_engineering_only",
    "author_context_id": R1["author_context_id"],
    "baseline_authorship_manifest_sha256": sha(STAGE1 / "candidates/authorship_manifest.json"),
    "repair_authorship_manifest_sha256": sha(STAGE2 / "candidates/authorship_manifest.json"),
    "candidate_execution_performed": True,
    "oracle_comparison_performed": True,
    "independent_validation_claimed": False,
    "study_arm_eligible": False,
    "parity_claimed": False,
    "phase4_exit_claimed": False,
    "summary": {"baseline_passes": sum(r["passed"] for r in baseline_rows.values()),
                "baseline_total": len(baseline_rows), "repair_passes": sum(r["passed"] for r in repair_rows.values()),
                "repair_total": len(repair_rows), "stale_v1_rejections": sum(r["rejected_before_dispatch"] for r in stale.values()),
                "stale_v1_total": len(stale),
                "stage1_v4_exact_after_candidate_id_removal": sum(equivalence["stage1_vs_v4"].values()),
                "stage2_v5_exact_after_candidate_id_removal": sum(equivalence["stage2_vs_v5"].values())},
    "equivalence": equivalence, "baseline_tasks": baseline_rows, "repair_tasks": repair_rows,
    "stale_baseline_probes": stale,
    "limitations": ["Project-authored runtime, simulator, and oracle; not independent validation.",
                    "Fixed allowlisted catalog; not autonomous tool discovery or runtime synthesis.",
                    "Sequential context is self-reported and filesystem isolation is procedural.",
                    "No study-arm execution, parity, participants, costs, or causal result."]
}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"summary": result["summary"], "report": str(OUT), "sha256": sha(OUT)}, indent=2))
