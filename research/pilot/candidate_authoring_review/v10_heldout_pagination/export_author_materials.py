"""Build a draft author packet and a byte-level input manifest."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASELINE_FILES = {
    "stage1_brief_draft.md": "baseline_brief.md",
    "baseline_task_contract.md": "public_contract_v1.md",
    "runtime/ir_schema.json": "ir_schema.json",
    "runtime/primitive_registry.json": "primitive_registry.json",
}
CHANGE_FILES = {
    "stage2_brief_draft.md": "change_brief.md",
    "changed_task_contract.md": "public_contract_v2.md",
}


def export(stage, destination, baseline=None, baseline_digest=None):
    files = {target: (ROOT / source).read_bytes()
             for source, target in BASELINE_FILES.items()}
    if stage == 2:
        if baseline is None or baseline_digest is None:
            raise ValueError("stage 2 requires a frozen baseline and its digest")
        raw = baseline.read_bytes()
        if sha256(raw).hexdigest() != baseline_digest:
            raise ValueError("baseline digest mismatch")
        files["baseline_candidate.json"] = raw
        files.update({target: (ROOT / source).read_bytes()
                      for source, target in CHANGE_FILES.items()})
    elif stage != 1 or baseline is not None or baseline_digest is not None:
        raise ValueError("stage 1 accepts no baseline artifact")

    destination.mkdir()
    inputs = destination / "inputs"
    inputs.mkdir()
    (destination / "output").mkdir()
    for name, data in files.items():
        (inputs / name).write_bytes(data)
    manifest = {"stage": stage, "status": "draft",
                "sha256": {name: sha256(data).hexdigest()
                           for name, data in sorted(files.items())}}
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=int, choices=(1, 2))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--baseline-digest")
    args = parser.parse_args()
    export(args.stage, args.destination, args.baseline, args.baseline_digest)
