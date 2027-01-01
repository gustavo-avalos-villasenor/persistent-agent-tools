"""Build and validate equal-information synthetic task packets for five arms.

Packets deliberately exclude expected outputs, mutation labels, and oracle
details. They are a preparation artifact; they do not emulate any study arm.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = ("M", "A", "B", "C", "D")
FORBIDDEN_CONTEXT_KEYS = frozenset({"expected_result", "changed_prefixes", "oracle",
                                    "mutation_class", "held_out_label", "acceptance_label"})
UNCONFIGURED_BUDGETS = ("model_family_version", "inference_settings", "compute_budget",
                        "network_conditions", "retry_budget", "wall_time_budget",
                        "tool_api_privileges", "exploration_budget")


def canonical_json(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256(value: object) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _inputs() -> tuple[dict, dict]:
    specs = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
    with (ROOT / "workflow_catalog.csv").open(newline="", encoding="utf-8") as f:
        catalog = {row["workflow_id"]: row for row in csv.DictReader(f)}
    return specs, catalog


def _forbidden_paths(value: object, prefix: str = "task_context") -> list[str]:
    paths = []
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}"
            if key in FORBIDDEN_CONTEXT_KEYS:
                paths.append(path)
            paths.extend(_forbidden_paths(child, path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            paths.extend(_forbidden_paths(child, f"{prefix}[{index}]"))
    return paths


def build_packets() -> list[dict]:
    specs, catalog = _inputs()
    packets = []
    for workflow_id in sorted(specs):
        spec, entry = specs[workflow_id], catalog[workflow_id]
        app = spec["app"]
        fixture_rel = Path("fixtures") / f"{app}_v1.json"
        fixture_path = ROOT / fixture_rel
        fixture_bytes = fixture_path.read_bytes()
        fixture_digest = hashlib.sha256(fixture_bytes).hexdigest()
        fixture_data = json.loads(fixture_bytes.decode("utf-8"))
        shared = {
            "workflow_id": workflow_id,
            "task_goal": entry["task_goal"],
            "input_payload": spec["payload"],
            "channel": spec["channel"],
            "application_id": app,
            "application_version": fixture_data["fixture_version"],
            "baseline_fixture": {"path": str(fixture_rel), "sha256": fixture_digest},
            "public_documents": [],
            "baseline_ui_observations": None,
            "baseline_api_observations": None,
        }
        task_context_hash = sha256(shared)
        for arm in ARMS:
            attempt_id = hashlib.sha256(f"{workflow_id}:{arm}:synthetic-packet-v1".encode()).hexdigest()[:16]
            packets.append({
                "packet_version": "1.0",
                "attempt_id": attempt_id,
                "arm": arm,
                "task_context": copy.deepcopy(shared),
                "task_context_sha256": task_context_hash,
                "budget_configuration": {name: None for name in UNCONFIGURED_BUDGETS},
                "status": "preparation_only_not_executable",
            })
    return packets


def validate_packets(packets: list[dict]) -> list[str]:
    errors = []
    expected_workflows = set(_inputs()[0])
    by_workflow: dict[str, list[dict]] = {}
    for i, packet in enumerate(packets):
        label = f"packet[{i}]"
        arm, context = packet.get("arm"), packet.get("task_context")
        if arm not in ARMS:
            errors.append(f"{label}: unknown arm")
        if not isinstance(context, dict):
            errors.append(f"{label}: task_context missing or malformed")
            continue
        wid = context.get("workflow_id", "")
        by_workflow.setdefault(wid, []).append(packet)
        leaked = _forbidden_paths(context)
        if leaked:
            errors.append(f"{label}: hidden evaluation data leaked: {sorted(leaked)}")
        if packet.get("task_context_sha256") != sha256(context):
            errors.append(f"{label}: task context hash mismatch")
    if set(by_workflow) != expected_workflows:
        errors.append("workflow set does not match the 12 registered synthetic tasks")
    for wid, group in by_workflow.items():
        if len(group) != len(ARMS) or {p.get("arm") for p in group} != set(ARMS):
            errors.append(f"{wid}: expected exactly one packet for each arm")
            continue
        contexts = [p["task_context"] for p in group]
        if any(context != contexts[0] for context in contexts[1:]):
            errors.append(f"{wid}: task information differs by arm")
        hashes = {p.get("task_context_sha256") for p in group}
        if len(hashes) != 1:
            errors.append(f"{wid}: shared context hashes differ by arm")
        if any(p.get("status") != "preparation_only_not_executable" for p in group):
            errors.append(f"{wid}: preparation packet incorrectly marked executable")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="write deterministic JSONL packet artifact")
    args = parser.parse_args()
    packets = build_packets()
    errors = validate_packets(packets)
    if errors:
        raise SystemExit("\n".join(errors))
    if args.write:
        args.write.write_text("".join(json.dumps(p, sort_keys=True, ensure_ascii=False) + "\n" for p in packets),
                              encoding="utf-8")
    unconfigured = sorted({key for packet in packets for key, value in packet["budget_configuration"].items()
                           if value is None})
    print(f"Packet checks passed: {len(packets)} packets; {len(packets)//len(ARMS)} workflows; "
          f"{len(ARMS)} arms. Unconfigured: {', '.join(unconfigured)}")
    print("Preparation artifact only: no arm was executed and no parity review is claimed.")


if __name__ == "__main__":
    main()
