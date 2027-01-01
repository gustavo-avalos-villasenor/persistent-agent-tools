"""Compare the frozen v0.8 reset contract probes with the actual project simulator."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[3]
ROOT = PROJECT / "research" / "pilot"
INDEPENDENT = ROOT / "oracle_reset_review" / "independent_v08_attempt3" / "results.json"
TASK_SPECS = ROOT / "task_specs.json"
ENV_SOURCE = PROJECT / "prototype" / "pilot_environment.py"
OUTPUT = ROOT / "oracle_reset_review" / "v08_project_runtime_crosswalk.json"
EXPECTED = {
    "independent_results_sha256": "86dc314eb8a1ec12ae05cc2cb6c3e1f9c9bac37027e497fcb2cad89406b5f0ad",
    "task_specs_sha256": "05e5a7a445f4b6e77008ff4e99d99c79fdda40e23434654613990dba0bb0f777",
    "environment_sha256": "8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


for label, path in (("independent_results_sha256", INDEPENDENT),
                    ("task_specs_sha256", TASK_SPECS),
                    ("environment_sha256", ENV_SOURCE)):
    actual = sha(path)
    if actual != EXPECTED[label]:
        raise RuntimeError(f"frozen {label} mismatch: {actual}")

sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, validate_execution_trace
from research.pilot.verify_reset_isolation import (
    RESET_MUTATIONS, canonical_hash, expected_dirty_environment,
    expected_environment, load_fixture, reset_contract, WRITES,
)

INDEPENDENT_RESULTS = json.loads(INDEPENDENT.read_text(encoding="utf-8"))
TASKS = json.loads(TASK_SPECS.read_text(encoding="utf-8"))["tasks"]
WRITE_TASK = WRITES


def run() -> dict[str, Any]:
    independent_by_key = {
        (probe["app_id"], probe["mutation_class"]): probe
        for probe in INDEPENDENT_RESULTS["probes"]
    }
    checks = []
    for app_id, workflow_id in WRITE_TASK.items():
        for mutation in RESET_MUTATIONS:
            independent = independent_by_key[(app_id, mutation)]
            env = PilotEnvironment(app_id)
            task = TASKS[workflow_id]
            result = env.run(workflow_id, copy.deepcopy(task["payload"]), channel=task["channel"])
            dirty_state_hash = env.state_hash()
            fixture, fixture_hash = load_fixture(app_id)
            if dirty_state_hash == fixture_hash:
                raise AssertionError(f"{workflow_id} did not dirty {app_id} state")
            env.apply_reset_probe_mutation(mutation)
            expected_dirty = expected_dirty_environment(app_id, mutation)
            if env.env != expected_dirty:
                raise AssertionError(f"project mutation {app_id}/{mutation} differs from frozen reset contract")
            dirty_environment_hash = canonical_hash(env.env)
            env.inject_reset_probe_state()
            pre_reset_state_hash = env.state_hash()
            pre_reset_environment_hash = canonical_hash(env.env)
            event_count = len(env.execution_trace)
            env.reset()
            final_state_hash = env.state_hash()
            final_environment_hash = canonical_hash(env.env)
            reset_event = env.execution_trace[-1]
            trace_errors = validate_execution_trace(env.execution_trace)

            assertions = {
                "dirty_environment_hash_matches_v08": dirty_environment_hash == independent["pre_reset_environment_sha256"],
                "v08_dirty_environment_exact_match": expected_dirty == independent["dirty_values"],
                "reset_state_matches_fixture": env.state == fixture,
                "reset_environment_matches_defaults": env.env == expected_environment(app_id),
                "reset_state_hash_matches_v08": final_state_hash == independent["post_reset_state_sha256"],
                "reset_environment_hash_matches_v08": final_environment_hash == independent["post_reset_environment_sha256"],
                "idempotency_cleared": env._idempotency == {},
                "reset_event_appended": reset_event.get("event_type") == "reset" and reset_event.get("sequence") == event_count + 1,
                "reset_trace_endpoints_match": reset_event.get("before_state_sha256") == pre_reset_state_hash
                    and reset_event.get("after_state_sha256") == final_state_hash
                    and reset_event.get("before_environment_sha256") == pre_reset_environment_hash
                    and reset_event.get("after_environment_sha256") == final_environment_hash,
                "trace_valid": not trace_errors,
            }
            # The independent Stage A harness stores pending failures separately;
            # the project runtime represents transient failure state in env fields.
            if not all(assertions.values()):
                raise AssertionError(f"crosswalk failed for {app_id}/{mutation}: {assertions}; trace={trace_errors}")
            checks.append({
                "app_id": app_id,
                "workflow_id_used_to_dirty_state": workflow_id,
                "mutation_class": mutation,
                "task_result_observed": result,
                "independent_dirty_environment_sha256": independent["pre_reset_environment_sha256"],
                "project_dirty_environment_sha256": dirty_environment_hash,
                "independent_post_reset_state_sha256": independent["post_reset_state_sha256"],
                "project_post_reset_state_sha256": final_state_hash,
                "independent_post_reset_environment_sha256": independent["post_reset_environment_sha256"],
                "project_post_reset_environment_sha256": final_environment_hash,
                "project_reset_event": reset_event,
                "assertions": assertions,
            })

    report = {
        "artifact": "independent v0.8 reset contract to project simulator crosswalk",
        "scope": "24 app-by-mutation cases; local synthetic fixtures and actual PilotEnvironment reset/mutation/run methods",
        "passed": len(checks), "failed": 0, "checks": checks,
        "pinned_inputs": {
            "independent_v08_results_sha256": sha(INDEPENDENT),
            "task_specs_sha256": sha(TASK_SPECS),
            "pilot_environment_sha256": sha(ENV_SOURCE),
        },
        "trace_mapping": "v0.8 records separate reset_boundary/reset_complete events; PilotEnvironment records one reset event with before/after hashes. This replay compares shared state/environment endpoints and continuity, not event schema identity.",
        "limitations": [
            "The project crosswalk is custodian-authored and not a human review.",
            "The v0.8 harness models pending failures as a separate queue; PilotEnvironment represents tested transient state with environment counters/flags, so internal representations are not identical.",
            "Synthetic single-process simulator evidence does not validate deployed tenant/session isolation or every adapter boundary.",
            "Final state hashes do not detect transient writes overwritten before observation.",
            "No comparator parity, participant feasibility, or confirmatory result is claimed.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"v0.8-to-project reset crosswalk passed: {len(checks)}/{len(checks)}")
    print(f"report sha256: {sha(OUTPUT)}")
    return report


if __name__ == "__main__":
    run()
