#!/usr/bin/env python3
"""After stage-1 freeze, prepare the public schema-change repair handoff."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGE1 = ROOT / "stage1_baseline"
STAGE2 = ROOT / "stage2_repair"
V7_SOURCE = ROOT.parent / "v7_ai_authoring_handoff"

CHANGE_NOTICE = """# Observed schema-change notice

The application contract has advanced since the baseline authoring stage.
For each workflow, use the current observed application schema and packet
input in `authoring_packets.json`. Preserve the operation semantics and repair
the existing candidate for the new contract. No expected outcome, state diff,
changed-path target, or oracle is supplied. The notice does not name the cause
or category of the application change; inspect the before/after public schema
observations and adapt only as needed.
"""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    stage1_manifest_path = STAGE1 / "candidates" / "authorship_manifest.json"
    if not stage1_manifest_path.exists():
        raise SystemExit("stage 1 must be authored and frozen before preparing stage 2")
    stage1_manifest = json.loads(stage1_manifest_path.read_text(encoding="utf-8"))
    if stage1_manifest.get("stage") != "baseline_v1" \
            or stage1_manifest.get("candidate_count") != 12 \
            or stage1_manifest.get("candidate_execution_performed") is not False \
            or stage1_manifest.get("oracle_comparison_performed") is not False:
        raise SystemExit("stage-1 candidate set is not a complete pre-execution freeze")
    for filename, digest in stage1_manifest["candidate_file_sha256"].items():
        if sha256(STAGE1 / "candidates" / filename) != digest:
            raise SystemExit(f"stage-1 candidate changed after freeze: {filename}")

    source_path = V7_SOURCE / "authoring_packets.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    packets = [p for p in source["packets"]
               if p["candidate_artifact_contract"]["app_schema"]["version"] == 2]
    if len(packets) != 12:
        raise ValueError("v8 requires exactly 12 repair packets")
    STAGE2.mkdir(parents=True, exist_ok=True)
    prior_dir = STAGE2 / "prior_candidates"
    prior_dir.mkdir(exist_ok=True)
    for path in sorted((STAGE1 / "candidates").glob("*.json")):
        if path.name not in {"AUTHOR_REPORT.json", "authorship_manifest.json"}:
            shutil.copy2(path, prior_dir / path.name)

    packet_set = {
        "packet_set_version": "v8-sequential-stage2-repair",
        "packet_count": 12,
        "task_count": 12,
        "schema_versions": [2],
        "source_packet_set_sha256": sha256(source_path),
        "parent_authorship_manifest_sha256": sha256(stage1_manifest_path),
        "packets": packets,
    }
    packet_path = STAGE2 / "authoring_packets.json"
    brief_path = STAGE2 / "AUTHOR_BRIEF.md"
    packet_path.write_text(json.dumps(packet_set, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    brief = f"""# V8 Stage 2: sequential schema-change repair

You are continuing the same authoring context from Stage 1. The frozen
baseline authorship manifest SHA-256 is `{packet_set['parent_authorship_manifest_sha256']}`.
Your prior candidate files are in `prior_candidates/`; they must be preserved.

The application has advanced to the observed schema in these 12 packets. Read
the current packet goal, input, schema, and public operation catalog. Repair
each corresponding baseline candidate so it conforms to the new observed
contract while preserving its intended workflow operation and semantics.
Produce exactly one new candidate per packet in `candidates/`; use the new
candidate ID and schema contract from that packet. Do not rewrite prior files.

The change notice is in `CHANGE_NOTICE.md`. No target outputs, expected state,
changed paths, final hashes, task specs, or oracle are supplied. Do not search
for them. Do not execute any candidate.

In `AUTHOR_REPORT.json`, record the same `author_context_id` used in Stage 1,
model (or say it is not exposed), `prompt_sha256` (SHA-256 of raw UTF-8 bytes
of this exact brief), authoring duration/token counts if available (otherwise
null), retries, manual interventions, empty `incomplete_packets`, the exact
`parent_authorship_manifest_sha256` above, and `observed_change_description`.
Freeze the Stage 2 candidates with `freeze_stage_candidates.py` only after all
outputs and the report are complete.

This is a synthetic sequential repair exercise over a fixed declarative
catalog. Do not claim runtime synthesis, study-arm status, parity, or empirical
outcomes.
"""
    brief_path.write_text(brief, encoding="utf-8")
    (STAGE2 / "CHANGE_NOTICE.md").write_text(CHANGE_NOTICE, encoding="utf-8")
    manifest = {
        "manifest_version": "v8-stage2-public-inputs-1",
        "stage": "repair_v2",
        "packet_set_sha256": sha256(packet_path),
        "author_brief_sha256": sha256(brief_path),
        "change_notice_sha256": sha256(STAGE2 / "CHANGE_NOTICE.md"),
        "parent_authorship_manifest_sha256": sha256(stage1_manifest_path),
        "parent_candidate_file_sha256": stage1_manifest["candidate_file_sha256"],
        "source_v7_packet_set_sha256": sha256(source_path),
        "stage_builder_sha256": sha256(Path(__file__).resolve()),
        "packet_count": 12,
        "stage2_created_after_stage1_freeze": True,
        "no_oracle_data_in_stage2_packet_set": True,
    }
    (STAGE2 / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                           encoding="utf-8")
    print(json.dumps({"stage": "repair_v2", "packet_count": len(packets),
                      "parent_authorship_manifest_sha256": manifest["parent_authorship_manifest_sha256"],
                      "packet_set_sha256": manifest["packet_set_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
