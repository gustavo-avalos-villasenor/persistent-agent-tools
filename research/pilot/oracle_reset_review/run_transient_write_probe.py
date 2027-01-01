"""Demonstrate and journal a transient simulator write erased before commit."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[3]
ROOT = PROJECT / "research" / "pilot"
TASKS_PATH = ROOT / "task_specs.json"
ENV_PATH = PROJECT / "prototype" / "pilot_environment.py"
OUTPUT = ROOT / "oracle_reset_review" / "transient_write_probe.json"
EXPECTED_ENV_SHA256 = "8dbcd31d9260c432876d398080d1298d0d9defb3d74dc6a31e04327e4121d0ed"
EXPECTED_TASKS_SHA256 = "05e5a7a445f4b6e77008ff4e99d99c79fdda40e23434654613990dba0bb0f777"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if sha(ENV_PATH) != EXPECTED_ENV_SHA256:
    raise RuntimeError("project simulator source hash changed")
if sha(TASKS_PATH) != EXPECTED_TASKS_SHA256:
    raise RuntimeError("task specification hash changed")

sys.path.insert(0, str(PROJECT))
from prototype.pilot_environment import PilotEnvironment, SafeFailure, validate_execution_trace


class JournalDict(dict):
    """Narrow dict wrapper recording writes to the customer collection."""

    def __init__(self, initial: dict[str, Any], journal: list[dict[str, Any]]):
        dict.__init__(self, initial)
        self.journal = journal

    def __deepcopy__(self, memo):
        return copy.deepcopy(dict(self), memo)

    def __setitem__(self, key: str, value: Any) -> None:
        old = copy.deepcopy(self.get(key)) if key in self else None
        self.journal.append({"op": "set", "path": f"/customers/{key}",
                             "existed_before": key in self,
                             "before_sha256": None if key not in self else sha_json(old),
                             "after_sha256": sha_json(value)})
        dict.__setitem__(self, key, value)

    def __delitem__(self, key: str) -> None:
        old = copy.deepcopy(self[key])
        self.journal.append({"op": "delete", "path": f"/customers/{key}",
                             "existed_before": True,
                             "before_sha256": sha_json(old), "after_sha256": None})
        dict.__delitem__(self, key)


def sha_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def main() -> dict[str, Any]:
    tasks = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    task = tasks["CRM-01"]
    env = PilotEnvironment("crm_synth")
    journal: list[dict[str, Any]] = []
    before_state = copy.deepcopy(env.state)
    before_state_hash = env.state_hash()
    original_dispatch = env._dispatch_with_renamed_identifier
    transient = {
        "customer_id": "TRANSIENT-PROBE-ONLY",
        "name": "Synthetic transient record",
        "email": "transient@example.invalid",
        "city": "Probe City",
        "status": "active",
    }

    def inject_then_fail(*args, **kwargs):
        original_customers = env.state["customers"]
        observed_customers = JournalDict(original_customers, journal)
        env.state["customers"] = observed_customers
        observed_customers[transient["customer_id"]] = transient
        del observed_customers[transient["customer_id"]]
        env.state["customers"] = original_customers
        raise SafeFailure("injected failure after transient write and rollback")

    env._dispatch_with_renamed_identifier = inject_then_fail
    try:
        env.run("CRM-01", copy.deepcopy(task["payload"]), channel=task["channel"])
        raise AssertionError("injected operation unexpectedly returned")
    except SafeFailure as exc:
        observed_error = str(exc)
    finally:
        env._dispatch_with_renamed_identifier = original_dispatch

    event = env.execution_trace[-1]
    after_state = copy.deepcopy(env.state)
    after_state_hash = env.state_hash()
    errors = validate_execution_trace(env.execution_trace)
    assertions = {
        "journal_records_transient_set_and_delete": [row["op"] for row in journal] == ["set", "delete"],
        "transient_path_absent_after_operation": transient["customer_id"] not in env.state["customers"],
        "final_state_equals_initial_state": before_state == after_state,
        "final_state_hash_equals_initial_hash": before_state_hash == after_state_hash,
        "operation_trace_reports_failed": event.get("outcome") == "failed",
        "operation_trace_reports_no_changed_paths": event.get("changed_paths") == [],
        "operation_trace_hashes_equal": event.get("before_state_sha256") == event.get("after_state_sha256"),
        "operation_trace_valid": not errors,
    }
    if not all(assertions.values()):
        raise AssertionError(f"transient-write demonstration failed: {assertions}; trace={errors}")

    report = {
        "artifact": "controlled transient-write observability probe",
        "scope": "single-process synthetic CRM-01; injected write followed by deletion before operation failure",
        "result": "final-state trace does not reveal the transient mutation; narrow write journal does",
        "pinned_inputs": {"pilot_environment_sha256": sha(ENV_PATH),
                          "task_specs_sha256": sha(TASKS_PATH)},
        "task_id": "CRM-01",
        "injected_error": observed_error,
        "write_journal": journal,
        "operation_trace_event": event,
        "assertions": assertions,
        "limitations": [
            "This is an intentionally injected fault, not a normal workflow write or a study result.",
    "The journal wraps only the top-level synthetic CRM customers mapping; it is not general nested write instrumentation.",
            "The implementation replaces the dispatch function for this probe and does not modify the frozen simulator source.",
            "No independent human review, deployed adapter validation, participant data, or arm parity is claimed.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("transient set/delete captured: 2 journal events; operation trace final-state diff: 0 paths")
    print(f"report sha256: {sha(OUTPUT)}")
    return report


if __name__ == "__main__":
    main()
