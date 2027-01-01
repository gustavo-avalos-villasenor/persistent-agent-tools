"""Record and verify the bytes of a staged author submission without running it."""

import argparse
from hashlib import sha256
import json
from pathlib import Path


OUTPUT_NAMES = {"candidate.json", "design.md", "authorship.json"}


def digest(data):
    return sha256(data).hexdigest()


def hashes(directory):
    entries = list(directory.iterdir())
    if any(item.is_symlink() or not item.is_file() for item in entries):
        raise ValueError(f"expected regular files in {directory}")
    return {item.name: digest(item.read_bytes()) for item in entries}


def snapshot(packet, manifest_digest, parent_bytes=None):
    raw_manifest = (packet / "manifest.json").read_bytes()
    if digest(raw_manifest) != manifest_digest:
        raise ValueError("packet manifest differs from the recorded release")
    manifest = json.loads(raw_manifest)
    inputs = hashes(packet / "inputs")
    if inputs != manifest["sha256"]:
        raise ValueError("packet inputs differ from the manifest")
    outputs = hashes(packet / "output")
    if outputs.keys() != OUTPUT_NAMES:
        raise ValueError("expected candidate.json, design.md, and authorship.json")
    stage = manifest["stage"]
    if stage == 2 and parent_bytes is not None:
        parent = json.loads(parent_bytes)
        if (parent["stage"] != 1
                or parent["outputs"]["candidate.json"] != inputs["baseline_candidate.json"]):
            raise ValueError("stage 2 baseline differs from the recorded stage 1 candidate")
    elif stage != 1 or parent_bytes is not None:
        raise ValueError("parent freeze is required only for stage 2")
    return {
        "format": "adapt-v10-author-freeze/1",
        "stage": stage,
        "packet_manifest_sha256": manifest_digest,
        "parent_freeze_sha256": digest(parent_bytes) if parent_bytes is not None else None,
        "outputs": outputs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "verify"))
    parser.add_argument("packet", type=Path)
    parser.add_argument("manifest_digest")
    parser.add_argument("record", type=Path)
    parser.add_argument("--parent", type=Path)
    args = parser.parse_args()
    try:
        observed = snapshot(args.packet, args.manifest_digest,
                            args.parent.read_bytes() if args.parent else None)
        if args.mode == "record":
            with args.record.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(observed, indent=2, sort_keys=True) + "\n")
        elif json.loads(args.record.read_bytes()) != observed:
            raise ValueError("submission differs from its freeze record")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(digest(args.record.read_bytes()))


if __name__ == "__main__":
    main()
