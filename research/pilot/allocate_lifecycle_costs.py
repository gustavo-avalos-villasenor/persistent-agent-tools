"""Allocate observed lifecycle resources to oracle-scored attempt cohorts.

This is an accounting aid, not a study analysis or a projection model. It
rejects engineering-smoke attempts and modeled workload scenarios.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = {"M", "A", "B", "C", "D"}
STAGES = {"feasibility_pilot", "confirmatory"}
ATTEMPT_STATUSES = {"completed", "failed", "stopped", "missing"}
RESOURCE_TYPES = {"human_time", "model_api", "compute", "infrastructure", "other"}
INVENTORY_STATUSES = {"allocated", "not_allocated", "not_applicable"}
SCOPE_TYPES = {"task_attempt", "workflow_artifact", "registry_release", "change_event", "study_shared"}
ALLOC_TOLERANCE = Decimal("0.000000001")

HEADERS = {
    "attempts": {"attempt_id", "study_stage", "assigned_arm", "workflow_id",
                 "assigned_attempt_status", "success_boolean", "safety_stop_boolean",
                 "input_instance_id", "oracle_version", "oracle_evidence_ref", "human_minutes_total",
                 "api_cost_currency", "compute_cost_currency", "infrastructure_cost_currency"},
    "activities": {"activity_id", "attempt_id", "participant_code", "role_code",
                    "artifact_version", "activity_code", "active_minutes"},
    "resources": {"resource_event_id", "study_stage", "assigned_arm", "scope_type",
                   "scope_id", "workflow_id", "resource_type", "activity_or_cost_component",
                   "person_or_resource_code", "role_code", "quantity", "unit", "direct_cost",
                   "currency", "observed_or_scenario", "evidence_ref", "allocation_rule_id",
                   "related_attempt_id", "start_utc", "stop_utc", "interruption_reason_code",
                   "observer_or_logger", "participant_confirmed_boolean", "ethics_determination_id"},
    "scenarios": {"scenario_id", "scenario_type", "assigned_arm", "study_stage", "scope_type",
                   "scope_id", "workflow_id", "workload_n", "attempt_id", "cohort_basis_ref",
                   "resource_inventory_evidence_ref"},
    "allocations": {"scenario_id", "resource_event_id", "attempt_id", "allocated_share",
                     "allocation_rule_id", "allocation_basis_ref"},
    "inventory": {"scenario_id", "resource_event_id", "accounting_status",
                   "exclusion_reason", "evidence_ref"},
}


class AllocationError(ValueError):
    pass


def _read_csv(path: Path, label: str) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None:
            raise AllocationError(f"{label}: missing header")
        missing = HEADERS[label] - set(reader.fieldnames)
        if missing:
            raise AllocationError(f"{label}: missing headers: {', '.join(sorted(missing))}")
        return list(reader.fieldnames), [row for row in reader if any((v or "").strip() for v in row.values())]


def _decimal(value: str, label: str, *, blank_ok: bool = False) -> Decimal | None:
    if value == "" and blank_ok:
        return None
    try:
        parsed = Decimal(value)
    except (InvalidOperation, TypeError):
        raise AllocationError(f"{label}: expected a decimal value") from None
    if not parsed.is_finite() or parsed < 0:
        raise AllocationError(f"{label}: expected a finite nonnegative value")
    return parsed


def _time_interval(start_text: str, stop_text: str, label: str) -> tuple[datetime, datetime]:
    try:
        start = datetime.fromisoformat(start_text.replace("Z", "+00:00"))
        stop = datetime.fromisoformat(stop_text.replace("Z", "+00:00"))
    except ValueError:
        raise AllocationError(f"{label}: timestamps must be ISO-8601") from None
    if start.tzinfo is None or stop.tzinfo is None:
        raise AllocationError(f"{label}: timestamps require an explicit timezone")
    if stop < start:
        raise AllocationError(f"{label}: stop timestamp precedes start timestamp")
    return start, stop


def _unique_index(rows: list[dict[str, str]], field: str, label: str) -> dict[str, dict[str, str]]:
    result = {}
    for row in rows:
        key = (row.get(field) or "").strip()
        if not key or key in result:
            raise AllocationError(f"{label}: missing or duplicate {field}: {key!r}")
        result[key] = row
    return result


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def allocate_observed(attempt_rows: list[dict[str, str]], activity_rows: list[dict[str, str]],
                      resource_rows: list[dict[str, str]], scenario_rows: list[dict[str, str]],
                      allocation_rows: list[dict[str, str]], inventory_rows: list[dict[str, str]],
                      source_hashes: dict[str, str]) -> dict:
    attempts = _unique_index(attempt_rows, "attempt_id", "attempts")
    resources = _unique_index(resource_rows, "resource_event_id", "resources")
    human_segments: dict[str, list[tuple[datetime, datetime, str]]] = defaultdict(list)
    if not attempts or not resources or not scenario_rows:
        raise AllocationError("observed scenarios require nonempty attempt, resource, and scenario records")

    for aid, row in attempts.items():
        if row["study_stage"] not in STAGES:
            raise AllocationError(f"{aid}: only feasibility_pilot/confirmatory attempts are eligible; got {row['study_stage']!r}")
        if row["assigned_arm"] not in ARMS or row["assigned_attempt_status"] not in ATTEMPT_STATUSES:
            raise AllocationError(f"{aid}: invalid arm or attempt status")
        if row["success_boolean"] not in {"true", "false"} or row["safety_stop_boolean"] not in {"true", "false"}:
            raise AllocationError(f"{aid}: success and stop flags must be true/false")
        if not row["input_instance_id"] or not row["oracle_version"] or not row["oracle_evidence_ref"]:
            raise AllocationError(f"{aid}: input instance and oracle evidence/version references are required")
        if row["safety_stop_boolean"] == "true" and (row["success_boolean"] != "false" or row["assigned_attempt_status"] != "stopped"):
            raise AllocationError(f"{aid}: a safety stop must be unsuccessful and stopped")
        if row["success_boolean"] == "true" and row["assigned_attempt_status"] != "completed":
            raise AllocationError(f"{aid}: successful attempt must have completed status")
        duplicated_costs = [name for name in ("api_cost_currency", "compute_cost_currency", "infrastructure_cost_currency")
                            if (row.get(name) or "").strip()]
        if duplicated_costs:
            raise AllocationError(f"{aid}: record monetary charges as resource events, not duplicate attempt totals: {', '.join(duplicated_costs)}")

    for event_id, row in resources.items():
        if row["study_stage"] not in STAGES or row["observed_or_scenario"] != "observed":
            raise AllocationError(f"{event_id}: observed allocator accepts only observed feasibility/confirmatory resources")
        if row["assigned_arm"] and row["assigned_arm"] not in ARMS:
            raise AllocationError(f"{event_id}: invalid assigned_arm")
        if row["resource_type"] not in RESOURCE_TYPES:
            raise AllocationError(f"{event_id}: invalid resource_type")
        if row["scope_type"] not in SCOPE_TYPES or not row["scope_id"] or not row["evidence_ref"]:
            raise AllocationError(f"{event_id}: scope and evidence reference are required")
        if not row["allocation_rule_id"] or not row["unit"]:
            raise AllocationError(f"{event_id}: allocation rule and quantity unit are required")
        if row["related_attempt_id"] and row["related_attempt_id"] not in attempts:
            raise AllocationError(f"{event_id}: orphan related_attempt_id")
        _decimal(row["quantity"], f"{event_id}.quantity")
        direct_cost = _decimal(row["direct_cost"], f"{event_id}.direct_cost", blank_ok=True)
        if (direct_cost is None) != (row["currency"] == ""):
            raise AllocationError(f"{event_id}: direct_cost and currency must be present together")
        if row["currency"] and not re.fullmatch(r"[A-Z]{3}", row["currency"]):
            raise AllocationError(f"{event_id}: currency must be a three-letter uppercase code")
        if row["resource_type"] == "human_time":
            if (row["unit"] != "person_minutes" or not row["role_code"].strip() or
                    not row["person_or_resource_code"].strip()):
                raise AllocationError(f"{event_id}: shared human time requires person_minutes, person code, and role")
            if row["related_attempt_id"]:
                raise AllocationError(f"{event_id}: attempt-specific human time belongs in the human activity log")
            if direct_cost is not None:
                raise AllocationError(f"{event_id}: raw human time must not embed wage conversion")
            if (row["participant_confirmed_boolean"] != "true" or not row["ethics_determination_id"] or
                    not row["observer_or_logger"] or row["interruption_reason_code"] not in {
                        "none", "participant_break", "external_interruption", "technical_interruption",
                        "supervisor_interruption", "other"}):
                raise AllocationError(f"{event_id}: shared human time lacks confirmation, ethics, observer, or interruption data")
            if row["interruption_reason_code"] == "other" and not row["notes_redacted"].strip():
                raise AllocationError(f"{event_id}: other interruption requires a brief redacted note")
            start, stop = _time_interval(row["start_utc"], row["stop_utc"], event_id)
            human_segments[row["person_or_resource_code"].strip()].append((start, stop, f"resource:{event_id}"))
            elapsed_minutes = Decimal(str((stop - start).total_seconds())) / Decimal(60)
            measured_minutes = _decimal(row["quantity"], f"{event_id}.quantity") or Decimal(0)
            if measured_minutes > elapsed_minutes + Decimal("0.01"):
                raise AllocationError(f"{event_id}: person_minutes exceeds elapsed segment")
            if row["interruption_reason_code"] == "none" and abs(measured_minutes - elapsed_minutes) > Decimal("0.05"):
                raise AllocationError(f"{event_id}: uninterrupted person_minutes differs from elapsed time")
        if row["allocation_rule_id"] == "not_allocated" and not row["evidence_ref"]:
            raise AllocationError(f"{event_id}: not_allocated resource needs a rationale/evidence reference")

    # Scenarios declare their entire outcome cohort, not just attempts receiving
    # a share of a particular shared event.
    scenarios: dict[str, dict] = {}
    for row in scenario_rows:
        sid = (row.get("scenario_id") or "").strip()
        if not sid:
            raise AllocationError("scenarios: scenario_id is required")
        if row["scenario_type"] != "observed":
            raise AllocationError(f"{sid}: modeled scenarios require a separate projection model")
        if row["study_stage"] not in STAGES or row["assigned_arm"] not in ARMS:
            raise AllocationError(f"{sid}: invalid stage or arm")
        if (row["scope_type"] not in SCOPE_TYPES or not row["scope_id"] or not row["workflow_id"] or
                not row["cohort_basis_ref"] or not row["resource_inventory_evidence_ref"]):
            raise AllocationError(f"{sid}: scope, workflow, cohort basis, and inventory evidence are required")
        try:
            n = int(row["workload_n"])
        except ValueError:
            raise AllocationError(f"{sid}: workload_n must be a positive integer") from None
        if n <= 0:
            raise AllocationError(f"{sid}: workload_n must be positive")
        metadata = {k: row[k] for k in ("scenario_type", "assigned_arm", "study_stage", "scope_type", "scope_id", "workflow_id", "workload_n", "cohort_basis_ref", "resource_inventory_evidence_ref")}
        group = scenarios.setdefault(sid, {"metadata": metadata, "attempt_ids": set()})
        if group["metadata"] != metadata:
            raise AllocationError(f"{sid}: scenario metadata differs across cohort rows")
        aid = row["attempt_id"].strip()
        if not aid or aid in group["attempt_ids"]:
            raise AllocationError(f"{sid}: missing or duplicate cohort attempt {aid!r}")
        attempt = attempts.get(aid)
        if attempt is None:
            raise AllocationError(f"{sid}: orphan cohort attempt {aid}")
        if (attempt["assigned_arm"] != row["assigned_arm"] or attempt["study_stage"] != row["study_stage"] or
                attempt["workflow_id"] != row["workflow_id"]):
            raise AllocationError(f"{sid}/{aid}: arm, stage, or workflow mismatch")
        group["attempt_ids"].add(aid)
    for sid, group in scenarios.items():
        expected_n = int(group["metadata"]["workload_n"])
        if len(group["attempt_ids"]) != expected_n:
            raise AllocationError(f"{sid}: workload_n={expected_n}, but cohort has {len(group['attempt_ids'])} attempts")

    inventory: dict[tuple[str, str], dict[str, str]] = {}
    for row in inventory_rows:
        sid, event_id = row["scenario_id"].strip(), row["resource_event_id"].strip()
        key = (sid, event_id)
        if key in inventory or sid not in scenarios or event_id not in resources:
            raise AllocationError(f"inventory: duplicate or orphan scenario/resource {key}")
        if row["accounting_status"] not in INVENTORY_STATUSES:
            raise AllocationError(f"{sid}/{event_id}: invalid accounting_status")
        if row["accounting_status"] != "allocated" and (not row["exclusion_reason"] or not row["evidence_ref"]):
            raise AllocationError(f"{sid}/{event_id}: exclusions require a reason and evidence reference")
        inventory[key] = row
    if not inventory:
        raise AllocationError("every observed scenario requires an explicit resource inventory")
    for sid in scenarios:
        if not any(key[0] == sid for key in inventory):
            raise AllocationError(f"{sid}: resource inventory is missing")

    allocation_groups: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    seen_allocations = set()
    for row in allocation_rows:
        sid, event_id, aid = row["scenario_id"].strip(), row["resource_event_id"].strip(), row["attempt_id"].strip()
        key = (sid, event_id)
        triple = (sid, event_id, aid)
        if triple in seen_allocations:
            raise AllocationError(f"duplicate allocation row {triple}")
        seen_allocations.add(triple)
        if key not in inventory or inventory[key]["accounting_status"] != "allocated":
            raise AllocationError(f"{sid}/{event_id}: allocation missing from inventory or not marked allocated")
        if sid not in scenarios or event_id not in resources or aid not in scenarios[sid]["attempt_ids"]:
            raise AllocationError(f"{sid}/{event_id}/{aid}: orphan or out-of-cohort allocation")
        event, scenario = resources[event_id], scenarios[sid]["metadata"]
        attempt = attempts[aid]
        if not row["allocation_rule_id"] or not row["allocation_basis_ref"]:
            raise AllocationError(f"{sid}/{event_id}: rule and allocation evidence are required")
        if event["allocation_rule_id"] != row["allocation_rule_id"]:
            raise AllocationError(f"{sid}/{event_id}: allocation rule differs from resource ledger")
        if event["study_stage"] != scenario["study_stage"]:
            raise AllocationError(f"{sid}/{event_id}: stage mismatch")
        if event["assigned_arm"] and event["assigned_arm"] != scenario["assigned_arm"]:
            raise AllocationError(f"{sid}/{event_id}: arm mismatch")
        if event["workflow_id"] and event["workflow_id"] != scenario["workflow_id"]:
            raise AllocationError(f"{sid}/{event_id}: workflow mismatch")
        if event["related_attempt_id"] and event["related_attempt_id"] != aid:
            raise AllocationError(f"{sid}/{event_id}: task-specific resource linked to wrong attempt")
        if event["scope_type"] == "task_attempt" and event["scope_id"] != aid:
            raise AllocationError(f"{sid}/{event_id}: task_attempt scope_id must equal attempt_id")
        if event["scope_type"] == "workflow_artifact" and (
                scenario["scope_type"] != "workflow_artifact" or event["scope_id"] != scenario["scope_id"]):
            raise AllocationError(f"{sid}/{event_id}: workflow-artifact scope mismatch")
        share = _decimal(row["allocated_share"], f"{sid}/{event_id}.allocated_share")
        if share is None or share <= 0 or share > 1:
            raise AllocationError(f"{sid}/{event_id}: allocated_share must be in (0,1]")
        if event["allocation_rule_id"] == "direct_attempt":
            if event["related_attempt_id"] != aid or share != Decimal("1"):
                raise AllocationError(f"{sid}/{event_id}: direct_attempt must link its source attempt at share 1")
        allocation_groups[key].append(row)

    for key, item in inventory.items():
        status = item["accounting_status"]
        rows = allocation_groups.get(key, [])
        event = resources[key[1]]
        if status == "allocated":
            if event["allocation_rule_id"] == "not_allocated" or not rows:
                raise AllocationError(f"{key}: allocated inventory requires allocatable event and allocation rows")
            total = sum((_decimal(r["allocated_share"], f"{key}.share") or Decimal(0) for r in rows), Decimal(0))
            if abs(total - Decimal(1)) > ALLOC_TOLERANCE:
                raise AllocationError(f"{key}: allocated shares sum to {total}, expected 1")
        elif rows:
            raise AllocationError(f"{key}: excluded resource must not have allocation rows")
        elif status == "not_allocated" and event["allocation_rule_id"] != "not_allocated":
            raise AllocationError(f"{key}: resource ledger must explicitly mark event not_allocated")

    for key in allocation_groups:
        if key not in inventory:
            raise AllocationError(f"allocation {key} is missing an inventory decision")

    # Every measured resource event must be accounted for somewhere. Scenarios
    # outside its scope must mark it not_applicable with evidence.
    inventoried_events = {event_id for _, event_id in inventory}
    unreferenced_events = sorted(set(resources) - inventoried_events)
    if unreferenced_events:
        raise AllocationError("resource events absent from all scenario inventories: " + ", ".join(unreferenced_events))

    activity_minutes = defaultdict(Decimal)
    for row in activity_rows:
        aid = row["attempt_id"].strip()
        if aid not in attempts:
            raise AllocationError(f"activity {row.get('activity_id')}: orphan attempt {aid}")
        if not row["role_code"] or not row["activity_code"]:
            raise AllocationError(f"activity {row.get('activity_id')}: role/activity required")
        participant = row["participant_code"].strip()
        if not participant:
            raise AllocationError(f"activity {row.get('activity_id')}: participant_code required")
        start, stop = _time_interval(row["start_utc"], row["stop_utc"], f"activity {row.get('activity_id')}")
        human_segments[participant].append((start, stop, f"activity:{row.get('activity_id')}"))
        minutes = _decimal(row["active_minutes"], f"activity {row.get('activity_id')}.active_minutes")
        if minutes is None:
            raise AllocationError(f"activity {row.get('activity_id')}: active_minutes required")
        activity_minutes[(aid, row["role_code"], row["activity_code"])] += minutes

    minutes_by_attempt = defaultdict(Decimal)
    for (aid, _role, _activity), minutes in activity_minutes.items():
        minutes_by_attempt[aid] += minutes
    for aid, attempt in attempts.items():
        declared = _decimal(attempt["human_minutes_total"], f"{aid}.human_minutes_total")
        if declared is None or abs(declared - minutes_by_attempt[aid]) > Decimal("0.01"):
            raise AllocationError(f"{aid}: human_minutes_total does not reconcile to activity segments")

    # A person cannot contribute the same elapsed interval in both logs, or in
    # overlapping segments. The SOP requires each active segment to be counted
    # once; participant_code and person_or_resource_code share one pseudonym space.
    for person_code, segments in human_segments.items():
        ordered = sorted(segments, key=lambda item: (item[0], item[1], item[2]))
        for previous, current in zip(ordered, ordered[1:]):
            if current[0] < previous[1]:
                raise AllocationError(
                    f"person {person_code}: overlapping human-time segments "
                    f"{previous[2]} and {current[2]} may double-count labor"
                )

    results = []
    for sid, group in sorted(scenarios.items()):
        meta = group["metadata"]
        member_ids = group["attempt_ids"]
        successes = sum(attempts[aid]["success_boolean"] == "true" for aid in member_ids)
        stops = sum(attempts[aid]["safety_stop_boolean"] == "true" for aid in member_ids)
        costs = defaultdict(Decimal)
        quantities = defaultdict(Decimal)
        shared_human = defaultdict(Decimal)
        unallocated = []
        excluded = []
        monetary_costs_missing = []
        scenario_inventory = [
            (key, row) for key, row in inventory.items() if key[0] == sid
        ]
        for (inventory_sid, event_id), decision in scenario_inventory:
            event = resources[event_id]
            if decision["accounting_status"] == "not_allocated":
                unallocated.append(event_id)
            elif decision["accounting_status"] == "not_applicable":
                excluded.append(event_id)
        for (alloc_sid, event_id), rows in allocation_groups.items():
            if alloc_sid != sid:
                continue
            event = resources[event_id]
            quantity = _decimal(event["quantity"], f"{event_id}.quantity") or Decimal(0)
            amount = _decimal(event["direct_cost"], f"{event_id}.direct_cost", blank_ok=True)
            if event["resource_type"] != "human_time" and amount is None:
                monetary_costs_missing.append(event_id)
            for row in rows:
                share = _decimal(row["allocated_share"], f"{event_id}.share") or Decimal(0)
                aid = row["attempt_id"]
                quantities[(event["resource_type"], event["activity_or_cost_component"], event["unit"])] += quantity * share
                if amount is not None:
                    costs[event["currency"]] += amount * share
                if event["resource_type"] == "human_time":
                    shared_human[(event["role_code"], event["activity_or_cost_component"])] += quantity * share
        for (aid, role, activity), minutes in activity_minutes.items():
            if aid in member_ids:
                shared_human[(role, activity)] += minutes
        currency_costs = {k: str(v) for k, v in sorted(costs.items())}
        monetary_complete = bool(currency_costs) and not unallocated and not monetary_costs_missing
        results.append({
            "scenario_id": sid,
            "scenario_type": "observed",
            "assigned_arm": meta["assigned_arm"],
            "study_stage": meta["study_stage"],
            "scope_type": meta["scope_type"],
            "scope_id": meta["scope_id"],
            "workflow_id": meta["workflow_id"],
            "workload_n": int(meta["workload_n"]),
            "assigned_attempts": len(member_ids),
            "successes": successes,
            "unsuccessful_attempts": len(member_ids) - successes,
            "safety_stops": stops,
            "direct_cost_by_currency": currency_costs,
            "direct_cost_per_assigned_attempt_by_currency": ({k: str(v / len(member_ids)) for k, v in costs.items()}),
            "direct_cost_per_success_by_currency": ({k: str(v / successes) for k, v in costs.items()} if successes else None),
            "human_person_minutes_by_role_and_activity": {
                f"{role}:{activity}": str(minutes) for (role, activity), minutes in sorted(shared_human.items())
            },
            "resource_quantities_by_type_component_and_unit": {
                f"{rtype}:{component}:{unit}": str(quantity)
                for (rtype, component, unit), quantity in sorted(quantities.items())
            },
            "not_allocated_resource_events": sorted(unallocated),
            "not_applicable_resource_events": sorted(excluded),
            "allocated_resource_events_missing_direct_cost": sorted(set(monetary_costs_missing)),
            "direct_monetary_accounting_eligible": monetary_complete and successes > 0,
            "total_human_inclusive_cost_estimate_eligible": False,
            "total_cost_limit": "Human minutes are not monetized in this observed allocator; wage-rate valuation and sensitivity analysis are separate and required for a scalar total-cost estimate.",
            "eligibility_limit": "accounting consistency only; inventory truth, time validity, parity, and causal interpretation require independent review",
        })

    return {
        "report_version": "observed-lifecycle-allocation-0.1",
        "study_stage": "observed_feasibility_or_confirmatory_only",
        "claim_eligible_as_arm_result": False,
        "projection_included": False,
        "input_source_sha256": source_hashes,
        "allocator_source_sha256": _sha256(Path(__file__).resolve()),
        "scenarios": results,
        "unreferenced_resource_events": unreferenced_events,
        "limitations": [
            "No modeled N or break-even projection is computed.",
            "Human time is reported as person-minutes and is not converted to wages.",
            "Currency totals are kept separate.",
            "The allocator cannot establish completeness or truth of evidence references, resource inventory, or use weights.",
            "No result is arm-level unless independent parity and study governance gates are separately satisfied.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts", type=Path, default=ROOT / "attempt_log_template.csv")
    parser.add_argument("--activities", type=Path, default=ROOT / "human_activity_log_template.csv")
    parser.add_argument("--resources", type=Path, default=ROOT / "lifecycle_resource_log_template.csv")
    parser.add_argument("--scenarios", type=Path, default=ROOT / "workload_scenarios_template.csv")
    parser.add_argument("--allocations", type=Path, default=ROOT / "resource_allocation_template.csv")
    parser.add_argument("--inventory", type=Path, default=ROOT / "scenario_resource_inventory_template.csv")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inputs = {
        "attempts": args.attempts, "activities": args.activities, "resources": args.resources,
        "scenarios": args.scenarios, "allocations": args.allocations, "inventory": args.inventory,
    }
    rows = {key: _read_csv(path, key)[1] for key, path in inputs.items()}
    report = allocate_observed(
        rows["attempts"], rows["activities"], rows["resources"], rows["scenarios"],
        rows["allocations"], rows["inventory"],
        {key: _sha256(path) for key, path in inputs.items()},
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(report['scenarios'])} observed scenario(s) to {args.output}")
    print("Observed accounting only; no projection, arm eligibility, or causal claim is produced.")


if __name__ == "__main__":
    main()
