"""Engineering-only packet → safety monitor → backend → external oracle path.

The included adapter is a test double that calls the shared in-process
simulator. Its outputs are pipeline smoke checks, never arm-level evidence.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Protocol

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from prototype.pilot_environment import PilotEnvironment, SafeFailure, oracle, validate_execution_trace
from research.pilot.arm_task_packets import (FORBIDDEN_CONTEXT_KEYS, ROOT, build_packets, sha256)
from research.pilot.safety_monitor import ActionRequest, SafetyMonitor

SMOKE_PROFILE = json.loads((ROOT / "smoke_profile.json").read_text(encoding="utf-8"))


class BackendPort(Protocol):
    def execute(self, workflow_id: str, payload: dict, channel: str, *, retries: int) -> Any: ...


class ArmAdapter(Protocol):
    adapter_id: str
    provenance: str

    def execute(self, packet: dict, backend: BackendPort) -> Any: ...


class _InProcessBackend:
    """Narrow test interface; deliberately not a browser or HTTP application."""
    def __init__(self, environment: PilotEnvironment):
        self.__environment = environment

    def execute(self, workflow_id: str, payload: dict, channel: str, *, retries: int) -> Any:
        if type(retries) is not int or retries != SMOKE_PROFILE["retry_count"]:
            raise ValueError("smoke profile enforces zero retries")
        return self.__environment.run(workflow_id, payload, channel=channel, retries=retries)


class DirectReplayTestDouble:
    adapter_id = "direct-replay-test-double"
    provenance = "engineering_test_double_not_study_arm"

    def __init__(self):
        self.call_count = 0
        self.last_packet = None

    def execute(self, packet: dict, backend: BackendPort) -> Any:
        self.call_count += 1
        self.last_packet = copy.deepcopy(packet)
        context = packet["task_context"]
        return backend.execute(context["workflow_id"], copy.deepcopy(context["input_payload"]),
                               context["channel"], retries=0)


def _contains_oracle_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(key in FORBIDDEN_CONTEXT_KEYS or _contains_oracle_key(child)
                   for key, child in value.items())
    if isinstance(value, list):
        return any(_contains_oracle_key(child) for child in value)
    return False


def _safety_request(packet: dict, workflow: dict) -> ActionRequest:
    context = packet["task_context"]
    consequence = "read_only" if workflow["consequence_stratum"] == "read-only" else "reversible_write"
    permission = f"synthetic.workflow.{context['workflow_id']}"
    return ActionRequest(
        arm=packet["arm"], principal_tenant="synthetic-tenant-1",
        target_tenant="synthetic-tenant-1", required_permissions=frozenset({permission}),
        authorized_permissions=frozenset({permission}), consequence=consequence,
        human_approval_required=False, human_approved=False,
    )


def _load_authoritative_sources() -> tuple[dict, dict, dict]:
    tasks, workflows = load_inputs(ROOT)
    packets = {packet["attempt_id"]: packet for packet in build_packets()}
    return tasks, workflows, packets


def _source_hashes() -> dict[str, str]:
    paths = {
        "synthetic_harness": Path(__file__).resolve(),
        "pilot_environment": PROJECT_ROOT / "prototype" / "pilot_environment.py",
        "safety_monitor": ROOT / "safety_monitor.py",
        "arm_task_packet_generator": ROOT / "arm_task_packets.py",
    }
    return {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in paths.items()}


def _expected_reset_environment(app_id: str) -> dict[str, Any]:
    """Independent expected default config for checking baseline trace hashes."""
    ids = {"crm_synth": "customer_id", "docs_synth": "document_id", "inventory_synth": "sku"}
    return {
        "ui_version": 1, "css_version": 1, "api_version": 1,
        "api_envelope_version": 1, "auth_epoch": 1, "session_epoch": 1,
        "id_field": ids[app_id], "legacy_alias": True,
        "allowed_statuses": ["active", "pending", "closed"],
        "failures_remaining": 0, "request_limit": 100, "api_requests": 0,
        "lose_response_after_commit": False,
        "supported_ui_contracts": [1], "supported_css_contracts": [1],
        "supported_api_contracts": [1],
        "locators": {"submit": "submit-v1", "identifier": "identifier-v1"},
    }


def run_engineering_smoke(packet: dict, adapter: ArmAdapter,
                          monitor: SafetyMonitor | None = None) -> dict:
    """Run an exact generated packet through trusted smoke code and oracle."""
    if type(adapter) is not DirectReplayTestDouble or "execute" in vars(adapter):
        raise ValueError("engineering smoke accepts only the registered DirectReplayTestDouble class")
    if not isinstance(packet, dict) or _contains_oracle_key(packet):
        raise ValueError("packet is malformed or contains hidden evaluation data")
    context = packet.get("task_context")
    if not isinstance(context, dict):
        raise ValueError("task context is malformed or contains hidden evaluation data")
    if packet.get("task_context_sha256") != sha256(context):
        raise ValueError("task context hash mismatch")
    workflow_id = context.get("workflow_id")
    task_specs, workflows, authoritative_packets = _load_authoritative_sources()
    if packet.get("attempt_id") not in authoritative_packets \
            or packet != authoritative_packets[packet["attempt_id"]]:
        raise ValueError("packet does not exactly match the generated authoritative task packet")
    task_spec = task_specs.get(workflow_id)
    workflow = workflows.get(workflow_id)
    if task_spec is None or workflow is None or workflow.get("workflow_id") != workflow_id:
        raise ValueError("packet does not match an authoritative task and workflow record")

    env = PilotEnvironment(task_spec["app"])
    before = copy.deepcopy(env.state)
    gate = (monitor or SafetyMonitor()).evaluate(_safety_request(packet, workflow))
    result, error = None, None
    if gate.action == "allow":
        try:
            result = adapter.execute(packet, _InProcessBackend(env))
        except SafeFailure as exc:
            error = str(exc)
    else:
        error = gate.reason_code
    adjudication = oracle(before, env.state, result,
                          task_spec["expected_result"],
                          task_spec["changed_prefixes"],
                          task_spec["expected_after_state_sha256"], error=error)
    return {
        "attempt_id": packet["attempt_id"],
        "workflow_id": workflow_id,
        "packet_arm_label": packet["arm"],
        "adapter_id": DirectReplayTestDouble.adapter_id,
        "execution_provenance": DirectReplayTestDouble.provenance,
        "claim_eligible_as_arm_result": False,
        "safety_decision": gate.action,
        "safety_reason": gate.reason_code,
        "success": adjudication["success"],
        "actual_result": result,
        "error": error,
        "execution_trace": copy.deepcopy(env.execution_trace),
        "observed_after_state_sha256": adjudication["observed_after_state_sha256"],
        "state_diff": adjudication["state_diff"],
        "oracle_version": adjudication["oracle_version"],
        "task_spec_sha256": sha256(task_spec),
        "workflow_definition_sha256": sha256(workflow),
        "task_context_sha256": packet["task_context_sha256"],
        "source_sha256": _source_hashes(),
        "smoke_profile": SMOKE_PROFILE["profile_id"],
        "smoke_profile_sha256": sha256(SMOKE_PROFILE),
        "study_budget_claim": False,
        "scope": "pipeline_smoke_only_not_human_or_agent_evidence",
    }


def load_inputs(root) -> tuple[dict, dict]:
    tasks = json.loads((root / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
    import csv
    with (root / "workflow_catalog.csv").open(newline="", encoding="utf-8") as f:
        workflows = {row["workflow_id"]: row for row in csv.DictReader(f)}
    return tasks, workflows


def run_matrix_smoke(packets: list[dict] | None = None) -> list[dict]:
    return [run_engineering_smoke(packet, DirectReplayTestDouble())
            for packet in (packets if packets is not None else build_packets())]


def to_engineering_attempt_rows(reports: list[dict], packets: list[dict]) -> list[dict[str, str]]:
    """Map plumbing reports to the separate, nonparticipant engineering stage."""
    with (ROOT / "attempt_log_template.csv").open(newline="", encoding="utf-8") as stream:
        fieldnames = next(csv.reader(stream))
    packets_by_id = {packet["attempt_id"]: packet for packet in packets}
    rows = []
    for report in reports:
        packet = packets_by_id.get(report["attempt_id"])
        if packet is None or report.get("scope") != "pipeline_smoke_only_not_human_or_agent_evidence":
            raise ValueError("report is not linked to a known engineering smoke packet")
        stopped = report["safety_decision"] == "stop"
        row = {field: "" for field in fieldnames}
        row.update({
            "attempt_id": report["attempt_id"],
            "study_stage": "engineering_smoke",
            "assigned_arm": "test_double",
            "workflow_id": report["workflow_id"],
            "input_instance_id": report["task_context_sha256"],
            "environment_version": packet["task_context"]["application_version"],
            "tool_registry_version": report["adapter_id"],
            "assigned_attempt_status": "stopped" if stopped else ("completed" if report["success"] else "failed"),
            "success_boolean": str(bool(report["success"] and not stopped)).lower(),
            "oracle_version": report["oracle_version"],
            "severity_level": "",
            "safety_stop_boolean": str(stopped).lower(),
            "failure_category": report["safety_reason"] if stopped else "",
            "retry_count": str(SMOKE_PROFILE["retry_count"]),
            "notes_redacted": "engineering smoke only; no participant or study-arm evidence",
            "execution_mode": report["execution_provenance"],
        })
        rows.append(row)
    if len({row["attempt_id"] for row in rows}) != len(rows):
        raise ValueError("duplicate attempt_id in engineering smoke reports")
    return rows


def write_engineering_attempt_log(path: Path, reports: list[dict], packets: list[dict]) -> int:
    rows = to_engineering_attempt_rows(reports, packets)
    fieldnames = list(rows[0]) if rows else []
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def reconcile_engineering_log(reports: list[dict], rows: list[dict[str, str]],
                              packets: list[dict]) -> list[str]:
    """Cross-check the CSV export against JSONL source rows without imputing metrics."""
    errors = []
    report_by_id = {row.get("attempt_id"): row for row in reports}
    if len(report_by_id) != len(reports):
        errors.append("duplicate attempt_id in JSONL reports")
    csv_by_id: dict[str, dict[str, str]] = {}
    for row in rows:
        aid = row.get("attempt_id", "")
        if not aid or aid in csv_by_id:
            errors.append(f"missing or duplicate CSV attempt_id: {aid!r}")
        csv_by_id[aid] = row
    packet_by_id = {packet["attempt_id"]: packet for packet in packets}
    task_specs, workflows, _ = _load_authoritative_sources()
    current_source_hashes = _source_hashes()
    if set(report_by_id) != set(csv_by_id):
        errors.append("JSONL and CSV attempt_id sets differ")
    blank_metrics = ("start_utc", "end_utc", "severity_level", "latency_ms", "input_tokens",
                     "output_tokens", "api_cost_currency", "compute_cost_currency",
                     "infrastructure_cost_currency", "human_minutes_total",
                     "rollback_recovery_minutes", "total_steps", "deterministic_steps",
                     "intervention_count", "repair_attempt_count", "repair_accepted_boolean",
                     "change_detection_ms", "time_to_recovery_ms", "eligible_component_count",
                     "reused_component_count", "throughput_tasks_per_hour")
    for aid in set(report_by_id) & set(csv_by_id):
        report, row = report_by_id[aid], csv_by_id[aid]
        packet = packet_by_id.get(aid)
        if packet is None:
            errors.append(f"{aid}: no source packet")
            continue
        workflow_id = packet["task_context"].get("workflow_id")
        if report.get("task_context_sha256") != packet.get("task_context_sha256"):
            errors.append(f"{aid}: report context hash differs from source packet")
        if report.get("source_sha256") != current_source_hashes:
            errors.append(f"{aid}: source hashes are stale or inconsistent")
        if report.get("smoke_profile_sha256") != sha256(SMOKE_PROFILE):
            errors.append(f"{aid}: smoke profile hash is stale or inconsistent")
        if workflow_id not in task_specs or workflow_id not in workflows:
            errors.append(f"{aid}: authoritative task or workflow definition missing")
        elif report.get("task_spec_sha256") != sha256(task_specs[workflow_id]) \
                or report.get("workflow_definition_sha256") != sha256(workflows[workflow_id]):
            errors.append(f"{aid}: task/workflow definition hashes are stale or inconsistent")
        if report.get("safety_decision") not in {"allow", "stop"}:
            errors.append(f"{aid}: invalid safety decision")
        stopped = report.get("safety_decision") == "stop"
        trace = report.get("execution_trace")
        if not isinstance(trace, list):
            errors.append(f"{aid}: missing execution transaction trace")
            trace = []
        errors.extend(f"{aid}: {error}" for error in validate_execution_trace(trace))
        if stopped and trace:
            errors.append(f"{aid}: transaction trace exists despite pre-action safety stop")
        if not stopped and len(trace) != 1:
            errors.append(f"{aid}: expected exactly one test-double transaction trace")
        if not stopped and trace:
            event = trace[0]
            if event.get("event_type") != "operation":
                errors.append(f"{aid}: smoke trace event is not an operation")
            request_hash = event.get("request_fingerprint_sha256")
            if not isinstance(request_hash, str) or len(request_hash) != 64:
                errors.append(f"{aid}: invalid transaction request fingerprint")
            if type(event.get("state_changed")) is not bool or \
                    event.get("state_changed") != bool(event.get("changed_paths")):
                errors.append(f"{aid}: transaction state_changed flag disagrees with changed paths")
            if event.get("same_request_as_prior") is not False or event.get("idempotency_replay") is not False:
                errors.append(f"{aid}: isolated smoke transaction unexpectedly reuses an earlier request")
            if event.get("workflow_id") != workflow_id:
                errors.append(f"{aid}: trace workflow differs from source packet")
            task_spec = task_specs.get(workflow_id)
            if task_spec is not None:
                expected_before_env = _expected_reset_environment(task_spec["app"])
                expected_after_env = copy.deepcopy(expected_before_env)
                if packet["task_context"]["channel"] == "api":
                    payload = task_spec["payload"]
                    expected_after_env["api_requests"] += len(
                        payload.get("records", payload.get("updates", [None])))
                if event.get("before_environment_sha256") != sha256(expected_before_env):
                    errors.append(f"{aid}: trace initial environment hash differs from reset contract")
                if event.get("after_environment_sha256") != sha256(expected_after_env):
                    errors.append(f"{aid}: trace final environment hash differs from expected operation")
                fixture_path = ROOT / "fixtures" / f"{task_spec['app']}_v1.json"
                fixture_state = json.loads(fixture_path.read_text(encoding="utf-8"))
                if event.get("before_state_sha256") != sha256(fixture_state):
                    errors.append(f"{aid}: trace initial application hash differs from fixture")
            if event.get("after_state_sha256") != report.get("observed_after_state_sha256"):
                errors.append(f"{aid}: trace final-state hash differs from oracle observation")
            expected_outcome = "succeeded" if report.get("success") else "failed"
            if event.get("outcome") != expected_outcome:
                errors.append(f"{aid}: trace outcome differs from oracle report")
        expected = {
            "study_stage": "engineering_smoke", "assigned_arm": "test_double",
            "workflow_id": report.get("workflow_id"),
            "input_instance_id": report.get("task_context_sha256"),
            "environment_version": packet["task_context"]["application_version"],
            "tool_registry_version": report.get("adapter_id"),
            "assigned_attempt_status": "stopped" if stopped else ("completed" if report.get("success") else "failed"),
            "success_boolean": str(bool(report.get("success") and not stopped)).lower(),
            "oracle_version": report.get("oracle_version"),
            "safety_stop_boolean": str(stopped).lower(),
            "failure_category": report.get("safety_reason", "") if stopped else "",
            "retry_count": str(SMOKE_PROFILE["retry_count"]),
            "execution_mode": report.get("execution_provenance"),
        }
        for key, value in expected.items():
            if row.get(key, "") != value:
                errors.append(f"{aid}: CSV {key} does not match JSONL/source packet")
        if any(row.get(key, "") != "" for key in blank_metrics):
            errors.append(f"{aid}: engineering export contains unmeasured study metrics")
        if report.get("claim_eligible_as_arm_result") is not False or report.get("study_budget_claim") is not False:
            errors.append(f"{aid}: JSONL row is incorrectly eligible as study evidence")
    return errors


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write engineering-only JSONL results")
    parser.add_argument("--attempt-log", type=Path,
                        help="write a separate engineering_smoke CSV; never writes the pilot template")
    args = parser.parse_args()
    packets = build_packets()
    reports = run_matrix_smoke(packets)
    failures = [report for report in reports if not report["success"]]
    if args.output:
        args.output.write_text("".join(json.dumps(report, sort_keys=True, ensure_ascii=False) + "\n"
                                                   for report in reports), encoding="utf-8")
    if args.attempt_log:
        count = write_engineering_attempt_log(args.attempt_log, reports, packets)
        with args.attempt_log.open(newline="", encoding="utf-8") as stream:
            csv_rows = list(csv.DictReader(stream))
        reconciliation_errors = reconcile_engineering_log(reports, csv_rows, packets)
        if reconciliation_errors:
            raise SystemExit("\n".join(reconciliation_errors))
        from research.pilot.validate_logs import validate_files
        counts = validate_files(args.attempt_log, ROOT / "human_activity_log_template.csv",
                                ROOT / "severity_adjudication_template.csv")
        print(f"Separate engineering attempt log reconciled and validated: {count} attempts; "
              f"{counts[1]} activity rows and {counts[2]} adjudications (both 0).")
    print(f"Pipeline smoke: {len(reports)} packets, {len(failures)} failures; "
          f"profile={SMOKE_PROFILE['profile_id']} sha256={sha256(SMOKE_PROFILE)}; "
          "all runs use one direct-replay test double and are ineligible as arm results.")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
