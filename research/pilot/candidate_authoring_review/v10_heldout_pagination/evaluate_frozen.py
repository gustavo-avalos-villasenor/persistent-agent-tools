"""Run the custodian evaluator on submissions linked to recorded stage freezes."""

import argparse
import json
from pathlib import Path

from author_freeze import digest, snapshot
from custodian.runner import POINTER_CHANGES, _lookup_nodes, canonical, evaluate, publish, read_json
from runtime.interpreter import Fault, decode_json
from evaluation_version import current_version


def load_submission(packet, freeze_path, freeze_digest, parent=None):
    raw = freeze_path.read_bytes()
    if digest(raw) != freeze_digest:
        raise ValueError("freeze record digest mismatch")
    recorded = json.loads(raw)
    if snapshot(packet, recorded["packet_manifest_sha256"], parent) != recorded:
        raise ValueError("packet or submission differs from its freeze")
    candidate = (packet / "output" / "candidate.json").read_bytes()
    if digest(candidate) != recorded["outputs"]["candidate.json"]:
        raise ValueError("candidate changed after freeze verification")
    return recorded["stage"], raw, candidate


def evaluation_manifest(committed_cases, baseline):
    """Bind repair locations from the baseline without changing assigned cases."""
    manifest = read_json(committed_cases)
    if type(manifest) is not dict or manifest.keys() != {"run_id", "cases"}:
        raise ValueError("committed manifest must contain only run_id and cases")
    try:
        plan = decode_json(baseline)
    except Fault:
        plan = None
    locations = []
    if type(plan) is dict:
        locations = [
            path for path, node in _lookup_nodes(plan).items()
            if type(node.get("pointer")) is str and node["pointer"] in POINTER_CHANGES
        ]
    return canonical({**manifest, "repair_lookup_locations": locations})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stage1", "stage2", "freeze1", "freeze2", "manifest", "version", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("freeze1-digest", "freeze2-digest", "manifest-digest", "version-digest"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("output already exists")
        version = args.version.read_bytes()
        if digest(version) != args.version_digest or json.loads(version) != current_version():
            raise ValueError("evaluation files differ from the recorded version")
        manifest = args.manifest.read_bytes()
        if digest(manifest) != args.manifest_digest:
            raise ValueError("case manifest differs from the recorded version")
        stage1, parent, v1 = load_submission(args.stage1, args.freeze1, args.freeze1_digest)
        stage2, _, v2 = load_submission(args.stage2, args.freeze2, args.freeze2_digest, parent)
        if (stage1, stage2) != (1, 2):
            raise ValueError("expected baseline and repair freezes in order")
        report = evaluate(evaluation_manifest(manifest, v1), v1, v2)
        report["committed_cases_sha256"] = args.manifest_digest
        if json.loads(version) != current_version():
            raise ValueError("evaluation files changed during the run")
        report["evaluation_version_sha256"] = args.version_digest
        report["author_freeze_sha256"] = {"v1": args.freeze1_digest, "v2": args.freeze2_digest}
        report["entry_point_sha256"] = digest(Path(__file__).read_bytes())
        publish(args.output, report)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(digest(args.output.read_bytes()))


if __name__ == "__main__":
    main()
