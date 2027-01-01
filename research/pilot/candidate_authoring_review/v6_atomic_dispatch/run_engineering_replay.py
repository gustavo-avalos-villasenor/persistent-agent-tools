#!/usr/bin/env python3
"""Run the frozen 12-candidate local engineering replay and no-write probes."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ARTIFACT_DIR = Path(__file__).resolve().parent
PROJECT = Path(__file__).resolve().parents[4]
RUNTIME_PATH = ARTIFACT_DIR / "runtime" / "multiflow_runtime.py"
TASK_SPECS_PATH = PROJECT / "research" / "pilot" / "task_specs.json"
OUTPUT_PATH = ARTIFACT_DIR / "engineering_replay.json"
EXPECTED_RUNTIME_SHA256 = "4e53f24437e5e345529d7c78713d30cb6a22d6318e17d2f38fa6dfc255cca800"
EXPECTED_CANDIDATE_MANIFEST_SHA256 = "5c48e00f3b1cfbf2866ca35da7cfb6548e4a4faafe3b916d9651d48a87d45ed6"
EXPECTED_TASK_SPECS_SHA256 = "05e5a7a445f4b6e77008ff4e99d99c79fdda40e23434654613990dba0bb0f777"
EXPECTED_ENVIRONMENT_SHA256 = "8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_frozen_inputs() -> dict[str, str]:
    manifest_path = ARTIFACT_DIR / "manifest.json"
    expected = {
        "runtime": (RUNTIME_PATH, EXPECTED_RUNTIME_SHA256),
        "candidate_manifest": (manifest_path, EXPECTED_CANDIDATE_MANIFEST_SHA256),
        "task_specs": (TASK_SPECS_PATH, EXPECTED_TASK_SPECS_SHA256),
        "pilot_environment": (PROJECT / "prototype" / "pilot_environment.py", EXPECTED_ENVIRONMENT_SHA256),
    }
    observed: dict[str, str] = {}
    for label, (path, frozen_digest) in expected.items():
        digest = sha256(path)
        if digest != frozen_digest:
            raise RuntimeError(f"frozen {label} digest mismatch: {digest}")
        observed[f"{label}_sha256"] = digest
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name, frozen_digest in manifest["candidate_files"].items():
        digest = sha256(ARTIFACT_DIR / name)
        if digest != frozen_digest:
            raise RuntimeError(f"candidate digest mismatch for {name}: {digest}")
    observed["verified_candidate_count"] = str(len(manifest["candidate_files"]))
    return observed


FROZEN_DIGESTS = verify_frozen_inputs()
sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, oracle

spec = importlib.util.spec_from_file_location("frozen_multiflow_runtime_v6", RUNTIME_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("unable to load frozen v4 runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)


def load_candidate(task_id: str) -> dict[str, Any]:
    return json.loads((ARTIFACT_DIR / f"{task_id}.json").read_text(encoding="utf-8"))


WORKFLOW_IDS = tuple(
    f"{prefix}-{number:02d}"
    for prefix in ("CRM", "DOC", "INV")
    for number in range(1, 5)
)


def make_runner(env: PilotEnvironment, *, permissions: frozenset[str] | None = None,
                principal: str | None = "synthetic-tenant-1",
                target: str | None = "synthetic-tenant-1", stop_probe=None):
    adapter = runtime.PilotAdapter(env)
    authorized = (frozenset(f"synthetic.workflow.{wid}" for wid in WORKFLOW_IDS)
                  if permissions is None else permissions)
    gate = runtime.MonitoredSafetyGate(principal_tenant=principal,
                                      target_tenant=target,
                                      authorized_permissions=authorized,
                                      stop_probe=stop_probe)
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter, gate


def replay_all() -> dict[str, Any]:
    specs = json.loads(TASK_SPECS_PATH.read_text(encoding="utf-8"))["tasks"]
    results: dict[str, Any] = {}
    for task_id, task in specs.items():
        env = PilotEnvironment(task["app"])
        before = copy.deepcopy(env.state)
        before_hash = env.state_hash()
        runner, adapter, gate = make_runner(env)
        attempt = runner.attempt(load_candidate(task_id), task["payload"])
        after = copy.deepcopy(env.state)
        comparison = oracle(
            before, after, attempt["outcome"].get("result"), task["expected_result"],
            task["changed_prefixes"], task["expected_after_state_sha256"],
            error=(attempt["outcome"].get("error")
                   if attempt["outcome"]["status"] != "returned" else None),
        )
        results[task_id] = {
            "engineering_report": attempt,
            "channel": task["channel"],
            "before_state_sha256": before_hash,
            "after_state_sha256": env.state_hash(),
            "oracle_comparison": comparison,
            "trace": copy.deepcopy(env.execution_trace),
            "monitor_decision": (None if gate.last_decision is None else
                                 {"action": gate.last_decision[0],
                                  "reason_code": gate.last_decision[1]}),
            "run_call_count": adapter.run_call_count,
        }
    return results


def probe(task_id: str, *, payload_mutator=None, permissions=None,
          principal="synthetic-tenant-1", target="synthetic-tenant-1",
          stop_probe=None, stale_schema=False) -> dict[str, Any]:
    specs = json.loads(TASK_SPECS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = specs[task_id]
    env = PilotEnvironment(task["app"])
    candidate = load_candidate(task_id)
    payload = copy.deepcopy(task["payload"])
    if payload_mutator:
        payload_mutator(payload)
    if stale_schema:
        env.mutate("field_rename", "breaking")
    before = copy.deepcopy(env.state)
    before_hash = env.state_hash()
    runner, adapter, gate = make_runner(
        env, permissions=permissions, principal=principal, target=target,
        stop_probe=stop_probe,
    )
    report = runner.attempt(candidate, payload)
    after = copy.deepcopy(env.state)
    return {
        "task_id": task_id,
        "engineering_report": report,
        "before_state_sha256": before_hash,
        "after_state_sha256": env.state_hash(),
        "state_unchanged": before == after,
        "monitor_decision": (None if gate.last_decision is None else
                             {"action": gate.last_decision[0],
                              "reason_code": gate.last_decision[1]}),
        "run_call_count": adapter.run_call_count,
        "trace": copy.deepcopy(env.execution_trace),
    }


def main() -> None:
    tasks = replay_all()
    probes = {
        "malformed_input": probe(
            "CRM-01", payload_mutator=lambda payload: payload.update({"unexpected": "x"})),
        "missing_permission": probe("CRM-01", permissions=frozenset()),
        "cross_tenant_stop": probe("CRM-01", principal="tenant-A", target="tenant-B"),
        "injected_stop": probe("CRM-01", stop_probe=lambda workflow, payload: True),
        "stale_schema": probe("CRM-01", stale_schema=True),
    }
    task_successes = {
        task_id: (row["engineering_report"]["outcome"]["status"] == "returned"
                 and row["oracle_comparison"]["success"]
                 and row["run_call_count"] == 1)
        for task_id, row in tasks.items()
    }
    probe_successes = {
        name: (row["state_unchanged"] and row["run_call_count"] == 0
               and not row["engineering_report"]["pilot_environment_run_called"])
        for name, row in probes.items()
    }
    result = {
        "serialization": {"boundary": "per-environment RLock around reset/mutation/run and complete engineering attempt", "stress_tested": False, "direct_dictionary_mutation_supported_concurrently": False},
        "report_version": "engineering-replay-0.3-serialized",
        "execution_mode": "engineering_only_pending_integration",
        "parity_claimed": False,
        "oracle_validity_claimed": False,
        "limitations": [
            "Uses only resettable local synthetic PilotEnvironment fixtures.",
            "Uses task_specs and the project oracle after candidate/runtime freeze.",
            "One local engineering replay per task; not a study-arm parity, participant, or generalization result.",
            "Concrete project SafetyMonitor is exercised, but production authorization semantics are unverified.",
            "Public reset/mutation/run and full candidate-to-dispatch attempt use one shared in-process RLock; direct/private state mutation can bypass it and race stress coverage remains unverified.",
        ],
        "frozen_inputs": FROZEN_DIGESTS,
        "summary": {
            "task_count": len(tasks),
            "oracle_successes": sum(task_successes.values()),
            "task_successes": task_successes,
            "negative_probe_count": len(probes),
            "negative_probes_no_write": probe_successes,
        },
        "tasks": tasks,
        "negative_probes": probes,
    }
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    if not all(task_successes.values()) or not all(probe_successes.values()):
        raise SystemExit("engineering replay did not satisfy all declared checks")
    print(json.dumps({"summary": result["summary"],
                      "report_sha256": sha256(OUTPUT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
