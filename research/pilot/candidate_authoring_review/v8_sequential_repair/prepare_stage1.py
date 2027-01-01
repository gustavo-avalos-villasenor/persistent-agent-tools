#!/usr/bin/env python3
"""Prepare the baseline-only public input for the staged v8 authoring exercise."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE1 = ROOT / "stage1_baseline"
SOURCE = ROOT.parent / "v7_ai_authoring_handoff"

BRIEF = """# V8 Stage 1: baseline candidate authoring

You are a fresh author in a temporally staged synthetic workflow-tool exercise.
For each of the 12 packets in `authoring_packets.json`, produce exactly one
candidate JSON object matching its `candidate_artifact_contract` and public
operation catalog. These are baseline schema observations only.

Use the catalog operation whose `workflow_id` and `channel` match the packet;
copy the exact app schema, identifiers, input fields, operation name, and
bindings. Return declarative JSON only. Do not add code or extra fields. Do not
search for task specs, expected outcomes, changed paths, final hashes, later
schema versions, or any Stage 2 materials. Do not execute candidates.

Save one file per `packet_id` in `candidates/`. In `AUTHOR_REPORT.json`, record
`author_context_id`, `model` (or state that it is not exposed), `prompt_sha256`
(the SHA-256 of the raw UTF-8 bytes of this exact file), authoring duration and
token counts if available (otherwise null), retries, manual interventions,
and incomplete packet IDs. Leave `incomplete_packets` nonempty if any packet
is unfinished. Freeze the baseline set with `freeze_stage_candidates.py`.

This is constrained design-time authoring from a fixed catalog. Do not claim
runtime synthesis, repair, study-arm status, parity, or empirical outcomes.
"""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    STAGE1.mkdir(parents=True, exist_ok=True)
    source_path = SOURCE / "authoring_packets.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    packets = [p for p in source["packets"]
               if p["candidate_artifact_contract"]["app_schema"]["version"] == 1]
    if len(packets) != 12:
        raise ValueError("v8 requires exactly 12 baseline packets")
    packet_set = {
        "packet_set_version": "v8-sequential-stage1-baseline-only",
        "packet_count": 12,
        "task_count": 12,
        "schema_versions": [1],
        "source_packet_set_sha256": sha256(source_path),
        "packets": packets,
    }
    packet_path = STAGE1 / "authoring_packets.json"
    brief_path = STAGE1 / "AUTHOR_BRIEF.md"
    packet_path.write_text(json.dumps(packet_set, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    brief_path.write_text(BRIEF, encoding="utf-8")
    manifest = {
        "manifest_version": "v8-stage1-public-inputs-1",
        "packet_set_sha256": sha256(packet_path),
        "author_brief_sha256": sha256(brief_path),
        "source_v7_packet_set_sha256": sha256(source_path),
        "stage_builder_sha256": sha256(Path(__file__).resolve()),
        "packet_count": 12,
        "stage": "baseline_only",
        "no_stage2_packets_in_directory": True,
    }
    (STAGE1 / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps({"stage": "baseline_only", "packet_count": len(packets),
                      "packet_set_sha256": manifest["packet_set_sha256"],
                      "brief_sha256": manifest["author_brief_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
