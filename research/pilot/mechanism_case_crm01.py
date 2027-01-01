"""Run a bounded, nonexperimental comparison of three CRM-01 lifecycle paths.

This is a mechanism trace, not an implementation of study arms B/C/D. It uses
project-authored candidates, the local simulator, and synthetic costs. In
particular, the D path selects a pre-existing v2 artifact; it does not generate
or repair one autonomously.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.deterministic_tool_pipeline import (  # noqa: E402
    ContractError,
    execute_candidate,
    load_json,
    validate_candidate,
)
from prototype.lifecycle_gate import (  # noqa: E402
    CostModel,
    LifecycleGate,
    TaskIntent,
    ToolRecord,
)
from prototype.pilot_environment import (  # noqa: E402
    PilotEnvironment,
    SafeFailure,
    oracle,
    validate_execution_trace,
)
from prototype.pilot_tool_bridge import _PilotCRMCandidateAdapter  # noqa: E402

ROOT = PROJECT_ROOT / "research" / "pilot"
PROTOTYPE = PROJECT_ROOT / "prototype"
TASKS_PATH = ROOT / "task_specs.json"
V1_PATH = PROTOTYPE / "tool_pilot_crm01_v1.json"
V2_PATH = PROTOTYPE / "tool_pilot_crm01_v2.json"
OUTPUT_PATH = ROOT / "mechanism_trace_crm01.json"


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return _sha256_bytes(raw)


def _source_hashes() -> dict[str, str]:
    paths = {
        "mechanism_case_crm01.py": Path(__file__).resolve(),
        "pilot_environment.py": PROTOTYPE / "pilot_environment.py",
        "pilot_tool_bridge.py": PROTOTYPE / "pilot_tool_bridge.py",
        "deterministic_tool_pipeline.py": PROTOTYPE / "deterministic_tool_pipeline.py",
        "lifecycle_gate.py": PROTOTYPE / "lifecycle_gate.py",
        "task_specs.json": TASKS_PATH,
        "candidate_v1.json": V1_PATH,
        "candidate_v2.json": V2_PATH,
    }
    return {name: _sha256_bytes(path.read_bytes()) for name, path in paths.items()}


def _new_mutated_environment() -> tuple[PilotEnvironment, _PilotCRMCandidateAdapter]:
    env = PilotEnvironment("crm_synth")
    env.mutate("field_rename", "breaking")
    return env, _PilotCRMCandidateAdapter(env)


def _run_candidate(candidate: dict[str, Any], *, label: str,
                   decision: dict[str, Any], spec: dict[str, Any],
                   task_id: str) -> dict[str, Any]:
    env, adapter = _new_mutated_environment()
    before = copy.deepcopy(env.state)
    before_hash = _sha256_json(before)
    payload = copy.deepcopy(spec["payload"])
    identifier_field = candidate["app_schema"]["fields"][0]
    if identifier_field != "customer_id":
        payload[identifier_field] = payload.pop("customer_id")

    result = None
    error = None
    oracle_result = None
    try:
        validate_candidate(candidate, adapter, task_id)
        result = execute_candidate(candidate, adapter, payload, task_id)
        result_for_oracle = copy.deepcopy(result)
        result_identifier = candidate["operation"]["bindings"]["identifier"]
        if (isinstance(result_for_oracle, dict)
                and isinstance(result_for_oracle.get("created"), dict)
                and result_identifier != "customer_id"):
            record = result_for_oracle["created"]
            record["customer_id"] = record.pop(result_identifier)
        oracle_result = oracle(before, env.state, result_for_oracle,
                               spec["expected_result"], spec["changed_prefixes"],
                               spec["expected_after_state_sha256"])
    except (ContractError, SafeFailure, ValueError, TypeError, KeyError) as exc:
        error = str(exc)

    trace_errors = validate_execution_trace(env.execution_trace)
    after_hash = _sha256_json(env.state)
    return {
        "path": label,
        "decision": decision,
        "candidate_id": candidate["candidate_id"],
        "candidate_sha256": _sha256_json(candidate),
        "observed_schema": adapter.schema(),
        "result": result,
        "result_after_contract_normalization": (
            oracle_result["actual_result"] if oracle_result is not None else None),
        "error": error,
        "before_state_sha256": before_hash,
        "after_state_sha256": after_hash,
        "state_unchanged_on_failure": bool(error) and before_hash == after_hash,
        "oracle": oracle_result,
        "oracle_passed": bool(oracle_result and oracle_result["success"]),
        "trace_event_count": len(env.execution_trace),
        "trace_errors": trace_errors,
        "safety_decisions": adapter.safety_decisions,
        "backend_call_count": adapter.backend_call_count,
    }


def build_case() -> dict[str, Any]:
    specs = load_json(TASKS_PATH)["tasks"]
    spec = specs["CRM-01"]
    v1, v2 = load_json(V1_PATH), load_json(V2_PATH)
    task_id = v1["task_id"]
    if v2["task_id"] != task_id:
        raise ValueError("candidate task IDs differ")

    # The fixed path retains the v1 contract. Validation must fail before a
    # write after the schema mutation.
    fixed = _run_candidate(v1, label="fixed_v1_fail_closed",
                           decision={"action": "reuse_v1", "reason": "fixed artifact; no maintenance"},
                           spec=spec, task_id=task_id)
    if fixed["oracle"] is not None:
        raise ValueError("the stale fixed candidate unexpectedly reached the task oracle")
    if not fixed["state_unchanged_on_failure"] or fixed["backend_call_count"] != 0:
        raise ValueError("the stale fixed candidate did not fail before application action")

    # The supplied-tool path has an explicit maintenance choice of the
    # already-authored v2 artifact. No construction or human time is measured.
    maintained = _run_candidate(
        v2, label="supplied_tool_v2_after_maintenance",
        decision={"action": "maintain_to_v2", "reason": "pre-supplied version selected for observed schema"},
        spec=spec, task_id=task_id)

    # D's deterministic policy sees the v1 record as stale. The selected
    # repair action is then mapped to the pre-existing v2 artifact; this is
    # not an autonomous repair operation.
    permissions = frozenset({"crm.workflow.CRM-01"})
    stale_record = ToolRecord(
        tool_id=v1["candidate_id"], capability_id="crm.customer.create",
        environment_fingerprint="crm-schema-v1",
        input_schema=(("customer_id", "string"), ("name", "string"),
                      ("email", "string"), ("city", "string"), ("status", "string")),
        permissions=permissions, validated=True, safety_floor_passed=True, version=1)
    intent = TaskIntent(
        capability_id="crm.customer.create", environment_fingerprint="crm-schema-v2",
        input_schema=(("account_id", "string"), ("name", "string"),
                      ("email", "string"), ("city", "string"), ("status", "string")),
        required_permissions=permissions, authorized_permissions=permissions,
        authorization_verified=True, consequence="reversible_write", human_approval=False,
        schema_confidence=0.999, candidate_tests_available=True, repair_allowed=True,
        generation_allowed=True, direct_agent_allowed=True,
        costs=CostModel(build_cost=20.0, repair_cost=4.0, validation_cost=2.0,
                        tool_execution_cost=0.5, direct_agent_cost=2.0,
                        maintenance_cost_per_reuse=0.1, projected_eligible_reuses=10,
                        estimate_confidence=0.95))
    lifecycle_decision = LifecycleGate().decide(intent, [stale_record])
    d_decision = {
        "action": lifecycle_decision.action,
        "reason_code": lifecycle_decision.reason_code,
        "break_even_reuses": lifecycle_decision.break_even_reuses,
        "selected_artifact_mapping": v2["candidate_id"] if lifecycle_decision.action == "repair" else None,
        "cost_inputs_are_synthetic": True,
    }
    if lifecycle_decision.action != "repair":
        raise ValueError(f"expected stale v1 record to route to repair, got {d_decision}")
    adapted = _run_candidate(v2, label="lifecycle_gate_repair_path",
                             decision=d_decision, spec=spec, task_id=task_id)

    if not maintained["oracle_passed"] or not adapted["oracle_passed"]:
        raise ValueError("maintained v2 path failed the project-authored task oracle")
    for item in (maintained, adapted):
        if item["trace_errors"] or item["backend_call_count"] != 1:
            raise ValueError(f"successful path has an invalid trace or call count: {item['path']}")

    return {
        "artifact_version": "mechanism-trace-0.1",
        "scope": "one synthetic CRM-01 workflow, one breaking field rename, three engineering paths",
        "claim_eligible_as_study_arm": False,
        "interpretation": (
            "Mechanism plumbing only. All candidates, costs, task semantics, simulator, and oracle "
            "are project-authored. The three paths are not independent B/C/D study conditions, "
            "do not measure labor or cost, and do not establish parity or causal effects."
        ),
        "task_id": "CRM-01",
        "mutation": {"class": "field_rename", "kind": "breaking",
                     "from": "customer_id", "to": "account_id"},
        "results": [fixed, maintained, adapted],
        "source_sha256": _source_hashes(),
    }


def main() -> None:
    report = build_case()
    OUTPUT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH.relative_to(PROJECT_ROOT)}")
    for item in report["results"]:
        print(f"{item['path']}: oracle={item['oracle_passed']}, "
              f"no_write_failure={item['state_unchanged_on_failure']}, "
              f"backend_calls={item['backend_call_count']}")
    print("Study arms/parity/causal claims: none")


if __name__ == "__main__":
    main()
