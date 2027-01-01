"""Reconcile preparatory and final reset actions in the frozen UI smoke."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SMOKE = ROOT / "ui_instance_reset_isolation_smoke_20261123_v2.json"
EXPECTED_CLIENTS = {
    label: ROOT / f"ui_instance_isolation_{label}_v2_client.json"
    for label in ("A", "B")
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    smoke = load(SMOKE)
    clients = {label: load(path) for label, path in EXPECTED_CLIENTS.items()}
    workflows = sorted(smoke["state_sha256_by_workflow"]["initial_A"])
    pre_rename = {
        label: sum(row.get("fixture_reset_status") == 200
                   for row in client["workflows"])
        for label, client in clients.items()
    }
    final = {
        label: sum(status == 200 for status in
                   smoke["reset_http_status_by_workflow"][label].values())
        for label in ("A", "B")
    }
    trace_events = {
        label: sum(count for count in
                   smoke["reset_trace_event_counts"][label].values())
        for label in ("A", "B")
    }
    states = smoke["state_sha256_by_workflow"]
    checks = {
        "both_client_smokes_reset_each_workflow_before_rename": (
            all(count == len(workflows) for count in pre_rename.values())),
        "both_instances_received_one_final_reset_per_workflow": (
            all(count == len(workflows) for count in final.values())),
        "all_final_reset_states_match_their_initial_hashes": (
            states["A_after_own_resets"] == states["initial_A"]
            and states["B_after_own_resets"] == states["initial_B"]),
        "each_instance_persisted_two_reset_events_per_workflow": (
            all(count == 2 for group in
                smoke["reset_trace_event_counts"].values()
                for count in group.values())),
        "reported_reset_trace_totals_reconcile_with_two_actions_per_workflow": (
            all(trace_events[label] == 2 * len(workflows)
                for label in ("A", "B"))),
        "all_source_smoke_checks_passed": smoke.get("passed") is True,
    }
    result = {
        "report_version": "ui-reset-action-count-audit-1",
        "classification": "read-only count reconciliation of frozen local synthetic smoke artifacts",
        "workflow_count_per_instance": len(workflows),
        "pre_rename_resets": pre_rename,
        "final_restoration_resets": final,
        "total_reset_http_actions": sum(pre_rename.values()) + sum(final.values()),
        "persisted_reset_trace_events": trace_events,
        "checks": checks,
        "passed": all(checks.values()),
        "source_sha256": {
            "audit_script": sha(Path(__file__).resolve()),
            "smoke_report": sha(SMOKE),
            "client_reports": {label: sha(path)
                               for label, path in EXPECTED_CLIENTS.items()},
        },
        "limitations": [
            "Counts replayed HTTP reset controls from project-authored local artifacts; not independent reset validity.",
            "The 24 final restoration resets are separate from 24 preparatory resets before renamed-schema submissions.",
            "Does not establish deployed tenant/session isolation, concurrent reset contention, participant evidence, or arm parity.",
        ],
    }
    out = ROOT / "ui_reset_action_count_audit_20261123.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
