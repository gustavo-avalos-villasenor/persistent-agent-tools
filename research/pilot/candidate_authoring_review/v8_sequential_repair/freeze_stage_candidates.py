#!/usr/bin/env python3
"""Freeze one v8 authoring stage using only that stage's public packets."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_report(report: Any, brief_path: Path, stage: str) -> None:
    required = {"author_context_id", "model", "prompt_sha256", "authoring_duration_seconds",
                "input_tokens", "output_tokens", "retries", "manual_interventions",
                "incomplete_packets"}
    if not isinstance(report, dict) or not required.issubset(report):
        raise ValueError(f"AUTHOR_REPORT.json must contain {sorted(required)}")
    for key in ("author_context_id", "model"):
        if not isinstance(report[key], str) or not report[key].strip():
            raise ValueError(f"{key} must be a nonempty string")
    if report["prompt_sha256"] != digest(brief_path) or not SHA256.fullmatch(report["prompt_sha256"]):
        raise ValueError("prompt_sha256 must match raw AUTHOR_BRIEF.md bytes")
    for key in ("authoring_duration_seconds", "input_tokens", "output_tokens", "retries"):
        value = report[key]
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{key} must be a nonnegative integer or null")
    if not isinstance(report["manual_interventions"], list):
        raise ValueError("manual_interventions must be a list")
    if not isinstance(report["incomplete_packets"], list) or report["incomplete_packets"]:
        raise ValueError("cannot freeze an incomplete packet set")
    if stage == "repair_v2":
        for key in ("parent_authorship_manifest_sha256", "observed_change_description"):
            if not isinstance(report.get(key), str) or not report[key].strip():
                raise ValueError(f"repair report must record {key}")


def validate_candidate(candidate: Any, packet: dict[str, Any]) -> None:
    contract = packet["candidate_artifact_contract"]
    if not isinstance(candidate, dict) or set(candidate) != set(contract["required_top_level_fields"]):
        raise ValueError(f"{packet['packet_id']}: top-level fields differ from contract")
    for key in ("candidate_id", "task_id", "artifact_version", "application_id", "app_schema"):
        expected = contract[key]
        if candidate.get(key) != expected or type(candidate.get(key)) is not type(expected):
            raise ValueError(f"{packet['packet_id']}: {key} mismatch")
    if type(candidate["artifact_version"]) is not int:
        raise ValueError(f"{packet['packet_id']}: artifact_version must be an integer")
    op = candidate.get("operation")
    if not isinstance(op, dict) or set(op) != {"name", "bindings"}:
        raise ValueError(f"{packet['packet_id']}: operation must contain name/bindings only")
    matches = [row for row in packet["public_operation_catalog"] if row.get("name") == op.get("name")]
    if len(matches) != 1:
        raise ValueError(f"{packet['packet_id']}: operation is not uniquely allowlisted")
    selected = matches[0]
    if selected.get("workflow_id") != packet.get("workflow_id"):
        raise ValueError(f"{packet['packet_id']}: operation workflow mismatch")
    if selected.get("channel") != packet.get("channel"):
        raise ValueError(f"{packet['packet_id']}: operation channel mismatch")
    if candidate.get("input_fields") != selected.get("input_fields"):
        raise ValueError(f"{packet['packet_id']}: input_fields mismatch")
    if op.get("bindings") != selected.get("bindings"):
        raise ValueError(f"{packet['packet_id']}: operation bindings mismatch")


def freeze(stage_dir: Path) -> dict[str, Any]:
    stage_dir = stage_dir.resolve()
    packets_path = stage_dir / "authoring_packets.json"
    brief_path = stage_dir / "AUTHOR_BRIEF.md"
    candidates_dir = stage_dir / "candidates"
    report_path = candidates_dir / "AUTHOR_REPORT.json"
    output_path = candidates_dir / "authorship_manifest.json"
    stage_data = read_json(packets_path)
    packets = stage_data.get("packets")
    if not isinstance(packets, list) or not packets:
        raise ValueError("stage packet set must contain packets")
    expected = {packet["packet_id"]: packet for packet in packets}
    if len(expected) != len(packets):
        raise ValueError("duplicate packet IDs")
    stage = str(stage_data.get("packet_set_version", ""))
    if stage not in {"v8-sequential-stage1-baseline-only", "v8-sequential-stage2-repair"}:
        raise ValueError("unknown or unsupported v8 authoring stage")
    report = read_json(report_path)
    stage_name = "repair_v2" if stage.endswith("repair") else "baseline_v1"
    validate_report(report, brief_path, stage_name)
    files = sorted(path for path in candidates_dir.glob("*.json")
                   if path.name not in {"AUTHOR_REPORT.json", "authorship_manifest.json"})
    found: dict[str, Any] = {}
    hashes: dict[str, str] = {}
    for path in files:
        packet = expected.get(path.stem)
        if packet is None:
            raise ValueError(f"unexpected candidate file: {path.name}")
        candidate = read_json(path)
        validate_candidate(candidate, packet)
        found[path.stem] = candidate
        hashes[path.name] = digest(path)
    missing = sorted(set(expected) - set(found))
    if missing:
        raise ValueError("incomplete candidates: " + ", ".join(missing))
    manifest = {
        "manifest_version": "v8-stage-candidate-freeze-1",
        "stage": stage_name,
        "packet_set_sha256": digest(packets_path),
        "author_brief_sha256": digest(brief_path),
        "freezer_sha256": digest(Path(__file__).resolve()),
        "author_report_sha256": digest(report_path),
        "candidate_count": len(found),
        "candidate_file_sha256": hashes,
        "candidate_execution_performed": False,
        "oracle_comparison_performed": False,
        "claim_eligible_as_arm_result": False,
    }
    output_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage_dir", type=Path)
    args = parser.parse_args()
    manifest = freeze(args.stage_dir)
    print(json.dumps({"stage": manifest["stage"],
                      "candidate_count": manifest["candidate_count"],
                      "candidate_execution_performed": False,
                      "oracle_comparison_performed": False}, indent=2))


if __name__ == "__main__":
    main()
