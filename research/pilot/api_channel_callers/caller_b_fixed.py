"""Fixed v1 caller. It never reads or updates the tool mapping."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from api_channel_common import INPUTS, execute, run_report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8775")
    parser.add_argument("--scenario", choices=["baseline", "changed"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    calls = {}
    for workflow_id, field in (("CRM-04", "customer_id"), ("INV-04", "sku")):
        payload = INPUTS["tasks"][workflow_id]["input_payload"]
        calls[workflow_id] = execute(args.base_url, workflow_id, payload, 1, field,
                                     f"B-fixed-{args.scenario}-{workflow_id}")
    report = run_report("B_fixed", args.scenario, calls, {
        "artifact": "immutable embedded v1 field/version map",
        "supports_automatic_schema_observation": False,
        "supports_self_modification": False,
    }, caller_source=__file__)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v["http_status"] for k, v in calls.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
