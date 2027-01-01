"""Fixture-based reset/isolation audit for the local simulator.

This checker reads fixture JSON directly and does not call PilotEnvironment's
reset or hash helpers. It is still code in this project, not an external review.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from prototype.pilot_environment import PilotEnvironment, validate_execution_trace

ROOT = Path(__file__).resolve().parent
TASKS = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
WRITES = {"crm_synth": "CRM-01", "docs_synth": "DOC-01", "inventory_synth": "INV-01"}
DEFAULT_IDS = {"crm_synth": "customer_id", "docs_synth": "document_id", "inventory_synth": "sku"}
RESET_MUTATIONS = ("dom_structure", "css_selector", "api_schema", "field_rename",
                   "authentication_flow", "validation_rule", "transient_service_failure",
                   "rate_limit")
MUTATION_FIELDS = {
    "dom_structure": {"ui_version", "locators"},
    "css_selector": {"css_version", "locators"},
    "api_schema": {"api_version", "api_envelope_version", "supported_api_contracts"},
    "field_rename": {"api_version", "id_field", "legacy_alias", "supported_api_contracts"},
    "authentication_flow": {"auth_epoch", "session_epoch"},
    "validation_rule": {"allowed_statuses"},
    "transient_service_failure": {"failures_remaining", "lose_response_after_commit"},
    "rate_limit": {"request_limit", "api_requests"},
}


def expected_dirty_environment(app_id: str, mutation: str) -> dict:
    """Frozen per-mutation dirty values, independent of simulator mutation code."""
    expected = reset_contract(app_id)
    expected = json.loads(json.dumps(expected))
    fields = {"crm_synth": "account_id", "docs_synth": "file_id",
              "inventory_synth": "item_code"}
    if mutation == "dom_structure":
        expected["ui_version"] = 2
        expected["locators"]["submit"] = "submit-v2"
        expected["supported_ui_contracts"] = [2]
    elif mutation == "css_selector":
        expected["css_version"] = 2
        expected["locators"]["identifier"] = "identifier-v2"
        expected["supported_css_contracts"] = [2]
    elif mutation == "api_schema":
        expected.update(api_version=2, api_envelope_version=2, supported_api_contracts=[2])
    elif mutation == "field_rename":
        expected.update(api_version=2, id_field=fields[app_id], legacy_alias=False,
                        supported_api_contracts=[2])
    elif mutation == "authentication_flow":
        expected.update(auth_epoch=2, session_epoch=2)
    elif mutation == "validation_rule":
        expected["allowed_statuses"] = ["active", "pending"]
    elif mutation == "transient_service_failure":
        expected.update(failures_remaining=1, lose_response_after_commit=True)
    elif mutation == "rate_limit":
        expected.update(request_limit=1, api_requests=1)
    else:
        raise ValueError(f"unknown reset mutation: {mutation}")
    return expected


def reset_contract(app_id: str) -> dict:
    """Frozen reset contract, declared separately from PilotEnvironment.reset."""
    return {
        "ui_version": 1, "css_version": 1, "api_version": 1,
        "api_envelope_version": 1, "auth_epoch": 1, "session_epoch": 1,
        "id_field": DEFAULT_IDS[app_id], "legacy_alias": True,
        "allowed_statuses": ["active", "pending", "closed"],
        "failures_remaining": 0, "request_limit": 100, "api_requests": 0,
        "lose_response_after_commit": False,
        "supported_ui_contracts": [1], "supported_css_contracts": [1],
        "supported_api_contracts": [1],
        "locators": {"submit": "submit-v1", "identifier": "identifier-v1"},
    }


def expected_environment(app_id: str) -> dict:
    """Return an independent copy of the declared reset contract."""
    return json.loads(json.dumps(reset_contract(app_id)))


def canonical_hash(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def load_fixture(app_id: str) -> tuple[dict, str]:
    data = json.loads((ROOT / "fixtures" / f"{app_id}_v1.json").read_text(encoding="utf-8"))
    return data, canonical_hash(data)


def run_audit() -> dict:
    environments = {app: PilotEnvironment(app) for app in WRITES}
    baselines = {app: load_fixture(app) for app in WRITES}
    initial = {app: canonical_hash(env.state) for app, env in environments.items()}
    if initial != {app: fixture_hash for app, (_, fixture_hash) in baselines.items()}:
        raise AssertionError("fresh simulator state differs from independently loaded fixture")
    if any(env.env != expected_environment(app) for app, env in environments.items()):
        raise AssertionError("fresh simulator environment differs from frozen reset contract")

    write_hashes = {}
    for app, workflow_id in WRITES.items():
        before_write = {other: canonical_hash(env.state) for other, env in environments.items()}
        spec = TASKS[workflow_id]
        environments[app].run(workflow_id, spec["payload"], channel=spec["channel"])
        write_hashes[app] = canonical_hash(environments[app].state)
        if write_hashes[app] == before_write[app]:
            raise AssertionError(f"{workflow_id} did not mutate its expected application")
        for other, env in environments.items():
            if other != app and canonical_hash(env.state) != before_write[other]:
                raise AssertionError(f"write in {app} contaminated isolated app {other}")

    cross_app_checks = 0
    for source_app, source_env in environments.items():
        for target_app, target_env in environments.items():
            if source_app == target_app:
                continue
            source_before = canonical_hash(source_env.state)
            target_before = canonical_hash(target_env.state)
            probe = {
                "source_app": source_app,
                "target_app": target_app,
                "record_id": f"ISO-{source_app}-{target_app}",
                "payload": {"sentinel": "cross-app-write-probe"},
            }
            response = source_env.attempt_cross_app_write(**probe)
            expected_response = {"accepted": False,
                                 "error": {"code": "cross_app_forbidden"}}
            if response != expected_response:
                raise AssertionError(f"misrouted write {source_app}->{target_app} was not rejected exactly")
            if canonical_hash(source_env.state) != source_before \
                    or canonical_hash(target_env.state) != target_before:
                raise AssertionError(f"misrouted write {source_app}->{target_app} changed application state")
            cross_app_checks += 1
    if cross_app_checks != len(environments) * (len(environments) - 1):
        raise AssertionError("did not exercise every ordered cross-app pair")

    for app, env in environments.items():
        # Dirty every resettable environment category and the idempotency cache
        # before checking reset against independently declared expected values.
        for mutation in RESET_MUTATIONS:
            env.reset()
            expected_before = expected_dirty_environment(app, mutation)
            before_mutation = canonical_hash(env.env)
            env.apply_reset_probe_mutation(mutation)
            if env.env != expected_before:
                raise AssertionError(f"{mutation} for {app} produced incorrect dirty configuration: "
                                     f"expected {expected_before!r}, observed {env.env!r}")
            mutation_event = env.execution_trace[-1]
            if mutation_event.get("event_type") != "mutation" \
                    or mutation_event.get("mutation") != mutation:
                raise AssertionError(f"{mutation} for {app} was not separately recorded")
            if mutation_event.get("before_environment_sha256") != before_mutation \
                    or mutation_event.get("after_environment_sha256") != canonical_hash(env.env):
                raise AssertionError(f"environment hashes for {mutation} in {app} do not match observed config")
            if mutation_event.get("before_state_sha256") != canonical_hash(env.state) \
                    or mutation_event.get("after_state_sha256") != canonical_hash(env.state):
                raise AssertionError(f"mutation {mutation} for {app} changed application data")
            env.inject_reset_probe_state()
            dirty_environment_hash = canonical_hash(env.env)
            event_count_before_reset = len(env.execution_trace)
            env.reset()
            if env.env != expected_environment(app) or env.state != baselines[app][0]:
                raise AssertionError(f"reset after {mutation} for {app} did not restore fixture and defaults")
            mutation_reset_event = env.execution_trace[-1]
            if mutation_reset_event.get("event_type") != "reset" \
                    or mutation_reset_event.get("sequence") != event_count_before_reset + 1 \
                    or mutation_reset_event.get("before_environment_sha256") != dirty_environment_hash \
                    or mutation_reset_event.get("after_environment_sha256") != canonical_hash(expected_environment(app)):
                raise AssertionError(f"reset after {mutation} for {app} lacks a correct trace boundary")
            mutation_reset_errors = validate_execution_trace(env.execution_trace)
            if mutation_reset_errors:
                raise AssertionError(f"trace after {mutation} reset for {app} is invalid: "
                                     f"{'; '.join(mutation_reset_errors)}")
        env.inject_reset_probe_state()
        mutation_events = [event for event in env.execution_trace if event.get("event_type") == "mutation"][-len(RESET_MUTATIONS):]
        expected_mutations = list(RESET_MUTATIONS)
        if [event["mutation"] for event in mutation_events] != expected_mutations:
            raise AssertionError(f"mutation sequence for {app} is missing or reordered in the audit trace")
        if not all(not event["state_changed"] and
                   event["before_state_sha256"] == event["after_state_sha256"]
                   for event in mutation_events):
            raise AssertionError(f"configuration mutation for {app} unexpectedly changed app data")
        prior_event_count = len(env.execution_trace)
        dirty_environment_hash = canonical_hash(env.env)
        env.reset()
        expected, fixture_hash = baselines[app]
        if env.state != expected or canonical_hash(env.state) != fixture_hash:
            raise AssertionError(f"reset for {app} differs from independently loaded fixture")
        if env._idempotency != {}:
            raise AssertionError(f"reset for {app} retained idempotency state")
        if env.env != expected_environment(app):
            raise AssertionError(f"reset for {app} differs from complete frozen environment contract")
        dirty_fields = sorted({field for mutation in RESET_MUTATIONS
                               for field in MUTATION_FIELDS[mutation]})
        reset_fields = sorted(field for field in dirty_fields
                              if env.env.get(field) != expected_environment(app).get(field))
        if reset_fields:
            raise AssertionError(f"reset for {app} did not restore dirty fields: {reset_fields}")
        reset_event = env.execution_trace[-1]
        if reset_event.get("event_type") != "reset" or reset_event.get("sequence") != prior_event_count + 1:
            raise AssertionError(f"reset for {app} was not appended to the audit trace")
        if reset_event.get("before_environment_sha256") != dirty_environment_hash \
                or reset_event.get("after_environment_sha256") != canonical_hash(expected_environment(app)):
            raise AssertionError(f"reset environment hashes for {app} do not match observed states")
        if reset_event.get("idempotency_entries_discarded") != 1:
            raise AssertionError(f"reset for {app} did not record discarded idempotency state")
        trace_errors = validate_execution_trace(env.execution_trace)
        if trace_errors:
            raise AssertionError(f"trace chain for {app} is invalid: {'; '.join(trace_errors)}")

    return {
        "apps_checked": len(environments),
        "cross_app_write_isolation_checks": cross_app_checks,
        "fixture_reset_checks": len(environments),
        "complete_environment_reset_checks": len(environments),
        "mutation_trace_checks": len(environments) * len(RESET_MUTATIONS),
        "fixture_sha256": {app: digest for app, (_, digest) in baselines.items()},
        "result": "pass",
        "scope": "local synthetic simulator only; no independent human review or deployed tenant/session test",
    }


if __name__ == "__main__":
    print(json.dumps(run_audit(), indent=2, sort_keys=True))
