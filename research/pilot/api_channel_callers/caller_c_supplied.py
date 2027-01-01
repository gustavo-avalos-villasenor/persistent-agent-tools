"""Persistent supplied-tool fixture with a deterministic maintenance step."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from api_channel_common import INPUTS, execute, rename_identifier, request, run_report

ROOT = Path(__file__).resolve().parent
TOOL = ROOT / "c_supplied_tool_v1.json"
DEFAULT_STATE = ROOT / "runs" / "c_supplied_tool_state.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8775")
    parser.add_argument("--scenario", choices=["baseline", "changed"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--state-path", type=Path, default=DEFAULT_STATE)
    args = parser.parse_args()
    supplied = (json.loads(args.state_path.read_text(encoding="utf-8"))
                if args.state_path.exists()
                else json.loads(TOOL.read_text(encoding="utf-8")))
    calls = {}
    execution_exceptions = {}
    for workflow_id in ("CRM-04", "INV-04"):
        contract = request(args.base_url, f"/api/v1/workflows/{workflow_id}")["body"]
        prior = supplied["contracts"][workflow_id]
        if contract["api_version"] != prior["api_version"] or contract["identifier_field"] != prior["identifier_field"]:
            # This models an explicit supplied-artifact maintenance operation.
            # It is deterministic fixture code, not measured assigned-system labor.
            supplied["history"].append({"workflow_id": workflow_id, "from": prior.copy(),
                                        "to": {"api_version": contract["api_version"],
                                               "identifier_field": contract["identifier_field"]}})
            supplied["contracts"][workflow_id] = {"api_version": contract["api_version"],
                                                    "identifier_field": contract["identifier_field"]}
        mapping = supplied["contracts"][workflow_id]
        payload = INPUTS["tasks"][workflow_id]["input_payload"]
        base_field = "customer_id" if workflow_id == "CRM-04" else "sku"
        payload = rename_identifier(payload, base_field, mapping["identifier_field"])
        try:
            calls[workflow_id] = execute(args.base_url, workflow_id, payload,
                                         mapping["api_version"], mapping["identifier_field"],
                                         f"C-supplied-{args.scenario}-{workflow_id}")
        except Exception as exc:  # Preserve the maintenance event even if execution fails.
            execution_exceptions[workflow_id] = {
                "exception_type": type(exc).__name__,
                "message": str(exc),
            }
            calls[workflow_id] = {"http_status": None, "transport_error": execution_exceptions[workflow_id]}
    args.state_path.parent.mkdir(parents=True, exist_ok=True)
    args.state_path.write_text(json.dumps(supplied, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = run_report("C_supplied", args.scenario, calls, {
        "persistent_artifact": "c_supplied_tool_v1.json",
        "maintained_state_path": str(args.state_path),
        "artifact_sha256_after_run": sha(args.state_path),
        "frozen_v1_artifact_sha256": sha(TOOL),
        "maintenance_events": supplied["history"][-2:] if args.scenario == "changed" else [],
        "maintenance_is_automated_fixture_logic": True,
        "maintenance_completed": True,
        "execution_completed": all(
            call.get("http_status") is not None
            and call.get("body", {}).get("status") == "completed"
            for call in calls.values()
        ),
        "execution_exceptions": execution_exceptions,
        "human_or_assigned_system_maintenance_minutes": None,
    }, caller_source=__file__)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v["http_status"] for k, v in calls.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
