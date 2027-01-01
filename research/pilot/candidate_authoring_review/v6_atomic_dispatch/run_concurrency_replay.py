#!/usr/bin/env python3
"""Deterministic threaded interleaving checks for the v6 cooperative lock."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
import threading
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
RUNTIME = HERE / "runtime" / "multiflow_runtime.py"
ENVIRONMENT = PROJECT / "prototype" / "pilot_environment.py"
TASKS = PROJECT / "research" / "pilot" / "task_specs.json"
OUTPUT = HERE / "concurrency_replay.json"
ITERATIONS = 20

EXPECTED = {
    "runtime": (RUNTIME, "4e53f24437e5e345529d7c78713d30cb6a22d6318e17d2f38fa6dfc255cca800"),
    "environment": (ENVIRONMENT, "8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed"),
    "candidate_manifest": (HERE / "manifest.json", "5c48e00f3b1cfbf2866ca35da7cfb6548e4a4faafe3b916d9651d48a87d45ed6"),
    "CRM-01_candidate": (HERE / "CRM-01.json", "ef22443b3046ac73bdf147dcae1f745bfa5354bd9f1bb3ed1ceef13861e3e5cd"),
    "task_specs": (TASKS, "05e5a7a445f4b6e77008ff4e99d99c79fdda40e23434654613990dba0bb0f777"),
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


PINNED = {}
for label, (path, expected) in EXPECTED.items():
    actual = digest(path)
    if actual != expected:
        raise RuntimeError(f"pinned {label} digest mismatch: {actual}")
    PINNED[label] = actual

sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment

spec = importlib.util.spec_from_file_location("multiflow_runtime_v6_concurrency", RUNTIME)
if spec is None or spec.loader is None:
    raise RuntimeError("cannot import pinned v6 runtime")
runtime = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runtime
spec.loader.exec_module(runtime)

CANDIDATE = json.loads((HERE / "CRM-01.json").read_text(encoding="utf-8"))
TASK = json.loads(TASKS.read_text(encoding="utf-8"))["tasks"]["CRM-01"]
WORKFLOWS = [f"{app}-{n:02d}" for app in ("CRM", "DOC", "INV") for n in range(1, 5)]


def make_runner(env: PilotEnvironment, stop_probe=None):
    adapter = runtime.PilotAdapter(env)
    gate = runtime.MonitoredSafetyGate(
        principal_tenant="synthetic-tenant-1",
        target_tenant="synthetic-tenant-1",
        authorized_permissions=frozenset(f"synthetic.workflow.{w}" for w in WORKFLOWS),
        stop_probe=stop_probe,
    )
    return runtime.EngineeringOnlyRunner(adapter, gate), adapter


def mutation_waits_for_dispatch(iteration: int) -> dict[str, Any]:
    env = PilotEnvironment("crm_synth")
    reached_gate, release_gate, mutation_started, mutation_done = (
        threading.Event(), threading.Event(), threading.Event(), threading.Event())
    errors: list[str] = []

    def pause_after_authorization(_workflow: str, _payload: dict[str, Any]) -> bool:
        reached_gate.set()
        if not release_gate.wait(3):
            raise TimeoutError("test did not release the authorized dispatch")
        return False

    runner, adapter = make_runner(env, pause_after_authorization)
    attempt_result: list[dict[str, Any]] = []

    def run_attempt() -> None:
        attempt_result.append(runner.attempt(CANDIDATE, TASK["payload"]))

    def mutate() -> None:
        mutation_started.set()
        try:
            env.mutate("field_rename", "breaking")
        except Exception as exc:  # preserved in the evidence if the path fails
            errors.append(f"{type(exc).__name__}: {exc}")
        finally:
            mutation_done.set()

    attempt_thread = threading.Thread(target=run_attempt, name=f"attempt-{iteration}")
    mutation_thread = threading.Thread(target=mutate, name=f"mutation-{iteration}")
    attempt_thread.start()
    if not reached_gate.wait(3):
        raise AssertionError("attempt did not reach the held pre-dispatch gate")
    mutation_thread.start()
    if not mutation_started.wait(3):
        raise AssertionError("mutation thread did not start")
    completed_while_dispatch_held = mutation_done.wait(0.02)
    release_gate.set()
    attempt_thread.join(3)
    mutation_thread.join(3)
    if attempt_thread.is_alive() or mutation_thread.is_alive():
        raise AssertionError("thread did not terminate")
    if errors:
        raise AssertionError(errors)
    attempt = attempt_result[0]
    if completed_while_dispatch_held:
        raise AssertionError("public mutation interleaved between validation and dispatch")
    if attempt["outcome"]["status"] != "returned" or not attempt["pilot_environment_run_called"]:
        raise AssertionError(f"expected pre-mutation task to dispatch: {attempt}")
    if env.env["id_field"] != "account_id" or adapter.run_call_count != 1:
        raise AssertionError("serialized post-dispatch mutation or call count is incorrect")
    return {"iteration": iteration, "mutation_completed_while_dispatch_held": False,
            "attempt_status": attempt["outcome"]["status"], "run_call_count": adapter.run_call_count,
            "final_id_field": env.env["id_field"], "ordering": "dispatch_then_mutation"}


def mutation_precedes_stale_attempt(iteration: int) -> dict[str, Any]:
    env = PilotEnvironment("crm_synth")
    runner, adapter = make_runner(env)
    before = env.state_hash()
    started = threading.Event()
    result: list[dict[str, Any]] = []

    def attempt() -> None:
        started.set()
        result.append(runner.attempt(CANDIDATE, TASK["payload"]))

    # Keep the lock while changing schema, ensuring the candidate observes only
    # the post-mutation contract and is rejected before any simulator call.
    with env.exclusive():
        env.mutate("field_rename", "breaking")
        thread = threading.Thread(target=attempt, name=f"stale-attempt-{iteration}")
        thread.start()
        if not started.wait(3):
            raise AssertionError("stale attempt did not start")
    thread.join(3)
    if thread.is_alive():
        raise AssertionError("stale attempt did not terminate")
    observed = result[0]
    if observed["pilot_environment_run_called"] or adapter.run_call_count != 0:
        raise AssertionError("stale candidate dispatched after breaking schema mutation")
    if observed["outcome"]["status"] != "stopped_or_failed" or observed["outcome"]["error_type"] != "CandidateError":
        raise AssertionError(f"stale candidate was not rejected by schema validation: {observed}")
    if env.state_hash() != before:
        raise AssertionError("rejected stale attempt changed application state")
    return {"iteration": iteration, "attempt_status": observed["outcome"]["status"],
            "error_type": observed["outcome"]["error_type"], "run_call_count": adapter.run_call_count,
            "state_unchanged": True, "ordering": "mutation_then_stale_rejection"}


def main() -> None:
    cases = [mutation_waits_for_dispatch(i) for i in range(1, ITERATIONS + 1)]
    cases.extend(mutation_precedes_stale_attempt(i) for i in range(1, ITERATIONS + 1))
    report = {
        "artifact": "v6 cooperative-lock threaded interleaving replay",
        "scope": "single Python process; public PilotEnvironment APIs; synthetic CRM-01",
        "iterations_per_ordering": ITERATIONS,
        "checks": {"dispatch_then_mutation": ITERATIONS, "mutation_then_stale_rejection": ITERATIONS},
        "passed": len(cases), "failed": 0, "cases": cases,
        "pinned_inputs": PINNED,
        "limitations": [
            "does not cover direct dictionary writes or private helper bypasses",
            "does not cover separate processes or external/deployed adapters",
            "uses project-authored synthetic environment and candidate",
            "does not establish independent oracle validity, arm parity, or participant feasibility",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"concurrency interleavings passed: {len(cases)}/{len(cases)}")
    print(f"report sha256: {digest(OUTPUT)}")


if __name__ == "__main__":
    main()
