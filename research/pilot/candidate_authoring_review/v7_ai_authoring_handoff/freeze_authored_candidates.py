"""Freeze candidate JSON outputs after oracle-free authoring.

This checks packet/DSL shape only. It does not execute candidates, consult task
oracles, determine semantic correctness, or claim study-arm eligibility.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PACKET_PATH = ROOT / "authoring_packets.json"
AUTHOR_REPORT_PATH = ROOT / "candidates" / "AUTHOR_REPORT.json"
OUTPUT_PATH = ROOT / "candidates" / "authorship_manifest.json"
HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read valid JSON from {path.name}: {exc}") from None


def _validate_author_report(report: Any) -> None:
    required = {"author_context_id", "model", "prompt_sha256",
                "authoring_duration_seconds", "input_tokens", "output_tokens",
                "retries", "manual_interventions", "incomplete_packets"}
    if not isinstance(report, dict) or not required.issubset(report):
        raise ValueError(f"AUTHOR_REPORT.json must include {sorted(required)}")
    for field in ("author_context_id", "model"):
        if not isinstance(report[field], str) or not report[field].strip():
            raise ValueError(f"AUTHOR_REPORT.json: {field} must be a nonempty string")
    if not isinstance(report["prompt_sha256"], str) or not HEX_SHA256.fullmatch(report["prompt_sha256"]):
        raise ValueError("AUTHOR_REPORT.json: prompt_sha256 must be lowercase SHA-256")
    for field in ("authoring_duration_seconds", "input_tokens", "output_tokens", "retries"):
        if report[field] is not None and (type(report[field]) is not int or report[field] < 0):
            raise ValueError(f"AUTHOR_REPORT.json: {field} must be a nonnegative integer or null")
    if not isinstance(report["manual_interventions"], list) or not isinstance(report["incomplete_packets"], list):
        raise ValueError("AUTHOR_REPORT.json: manual_interventions and incomplete_packets must be lists")
    if report["incomplete_packets"]:
        raise ValueError("cannot freeze candidate set while incomplete_packets is nonempty")


def validate_candidate(candidate: Any, packet: dict[str, Any]) -> None:
    contract = packet["candidate_artifact_contract"]
    required = set(contract["required_top_level_fields"])
    if not isinstance(candidate, dict) or set(candidate) != required:
        raise ValueError(f"{packet['packet_id']}: candidate top-level fields differ from contract")
    for field in ("candidate_id", "task_id", "artifact_version", "application_id", "app_schema"):
        expected = contract[field]
        if candidate.get(field) != expected or type(candidate.get(field)) is not type(expected):
            raise ValueError(f"{packet['packet_id']}: candidate {field} mismatch")
    if type(candidate["artifact_version"]) is not int:
        raise ValueError(f"{packet['packet_id']}: artifact_version must be integer")
    operation = candidate.get("operation")
    if not isinstance(operation, dict) or set(operation) != {"name", "bindings"}:
        raise ValueError(f"{packet['packet_id']}: operation must contain exactly name/bindings")
    catalog = {row["name"]: row for row in packet["public_operation_catalog"]}
    selected = catalog.get(operation.get("name"))
    if selected is None:
        raise ValueError(f"{packet['packet_id']}: operation is not in the public allowlist")
    if selected.get("workflow_id") != packet.get("workflow_id"):
        raise ValueError(
            f"{packet['packet_id']}: selected operation is not bound to this workflow"
        )
    if selected.get("channel") != packet.get("channel"):
        raise ValueError(
            f"{packet['packet_id']}: selected operation channel differs from task channel"
        )
    if candidate.get("input_fields") != selected["input_fields"]:
        raise ValueError(f"{packet['packet_id']}: input_fields do not match selected operation")
    if operation.get("bindings") != selected["bindings"]:
        raise ValueError(f"{packet['packet_id']}: bindings do not match selected operation")


def freeze(candidates_dir: Path, output_path: Path) -> dict[str, Any]:
    packet_set = _load(PACKET_PATH)
    report_path = candidates_dir / "AUTHOR_REPORT.json"
    report = _load(report_path)
    _validate_author_report(report)
    packet_set_hash = sha256(PACKET_PATH)
    expected_packets = {packet["packet_id"]: packet for packet in packet_set["packets"]}
    candidate_paths = sorted(candidates_dir.glob("*.json"))
    candidate_paths = [path for path in candidate_paths if path.name != report_path.name
                       and path != output_path]
    found: dict[str, dict[str, Any]] = {}
    file_hashes: dict[str, str] = {}
    for path in candidate_paths:
        packet_id = path.stem
        packet = expected_packets.get(packet_id)
        if packet is None:
            raise ValueError(f"unexpected candidate file: {path.name}")
        if packet_id in found:
            raise ValueError(f"duplicate candidate output for {packet_id}")
        candidate = _load(path)
        validate_candidate(candidate, packet)
        found[packet_id] = candidate
        file_hashes[path.name] = sha256(path)
    missing = sorted(set(expected_packets) - set(found))
    if missing:
        raise ValueError("candidate set incomplete: " + ", ".join(missing))
    manifest = {
        "manifest_version": "v7-authored-candidates-freeze-1",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "packet_set_sha256": packet_set_hash,
        "freezer_sha256": sha256(Path(__file__).resolve()),
        "author_report_sha256": sha256(report_path),
        "candidate_count": len(found),
        "candidate_file_sha256": file_hashes,
        "structural_validation": "passed against packet fields and public operation catalog",
        "candidate_execution_performed": False,
        "oracle_comparison_performed": False,
        "claim_eligible_as_arm_result": False,
        "limitations": [
            "Structural conformance does not establish semantic correctness or task-oracle agreement.",
            "The custodian must preserve this frozen output before any target/oracle comparison.",
            "No runtime LLM synthesis, study-arm parity, participant outcome, or causal result is established.",
        ],
    }
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, default=ROOT / "candidates")
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    args = parser.parse_args()
    manifest = freeze(args.candidates, args.output)
    print(json.dumps({"manifest": str(args.output),
                      "candidate_count": manifest["candidate_count"],
                      "candidate_execution_performed": False,
                      "oracle_comparison_performed": False}, indent=2))


if __name__ == "__main__":
    main()
