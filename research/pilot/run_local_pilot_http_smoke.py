#!/usr/bin/env python3
"""Drive the synthetic pilot form over loopback HTTP; never a human study run."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent.parent
TASKS_PATH = ROOT / "task_specs.json"
CATALOG_PATH = ROOT / "workflow_catalog.csv"
APP_PATH = ROOT / "local_pilot_web_app.py"
ENV_PATH = PROJECT / "prototype/pilot_environment.py"
SAFETY_PATH = ROOT / "safety_monitor.py"
RENAMES = {"crm_synth": ("customer_id", "account_id"),
           "docs_synth": ("document_id", "file_id"),
           "inventory_synth": ("sku", "item_sku")}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rename_keys(value, old: str, new: str):
    if isinstance(value, dict):
        return {(new if k == old else k): rename_keys(v, old, new)
                for k, v in value.items()}
    if isinstance(value, list):
        return [rename_keys(v, old, new) for v in value]
    return value


def contains_key(value, key: str) -> bool:
    if isinstance(value, dict):
        return key in value or any(contains_key(v, key) for v in value.values())
    if isinstance(value, list):
        return any(contains_key(v, key) for v in value)
    return False


def form_fields(workflow: str, payload: dict) -> dict[str, str]:
    fields = {"workflow_id": workflow}
    for key, value in payload.items():
        fields[key] = json.dumps(value, ensure_ascii=False, separators=(",", ":")) \
            if isinstance(value, (list, dict)) else str(value)
    return fields


def request(url: str, *, method="GET", fields=None, origin=True, host=None):
    headers = {"Host": host or url.split("/")[2]}
    if method == "POST":
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        if origin:
            headers["Origin"] = "http://" + (host or url.split("/")[2])
        body = urlencode(fields or {}).encode()
    else:
        body = None
    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=5) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:18769")
    parser.add_argument("--server-report", type=Path, default=ROOT / "local_pilot_ui_smoke_20261123.json")
    parser.add_argument("--output", type=Path, default=ROOT / "local_pilot_http_smoke_20261123.json")
    args = parser.parse_args()
    if not args.base_url.startswith("http://127.0.0.1:"):
        raise SystemExit("refusing non-loopback target")
    tasks = json.loads(TASKS_PATH.read_text(encoding="utf-8"))["tasks"]
    with CATALOG_PATH.open(newline="", encoding="utf-8") as f:
        catalog = {r["workflow_id"]: r for r in csv.DictReader(f)}
    rows = []
    failures = []

    for workflow, task in tasks.items():
        app = task["app"]
        old, new = RENAMES[app]
        page_url = f"{args.base_url}/?workflow_id={workflow}"
        code, page = request(page_url)
        page_ok = (code == 200 and 'action="/submit"' in page
                   and workflow in page and "expected_after_state_sha256" not in page
                   and "oracle-comparison" not in page.lower())
        if not page_ok:
            failures.append(f"baseline_render:{workflow}:{code}")

        baseline_code, baseline_html = request(
            f"{args.base_url}/submit", method="POST",
            fields=form_fields(workflow, task["payload"]))
        baseline_ok = (baseline_code == 200 and "Application status: accepted" in baseline_html)
        if not baseline_ok:
            failures.append(f"baseline_submit:{workflow}:{baseline_code}")

        reset_code, _ = request(
            f"{args.base_url}/control", method="POST",
            fields={"workflow_id": workflow, "action": "reset"})
        if reset_code != 200:
            failures.append(f"fixture_reset:{workflow}:{reset_code}")

        control_code, _ = request(
            f"{args.base_url}/control", method="POST",
            fields={"workflow_id": workflow, "action": "rename"})
        if control_code != 200:
            failures.append(f"rename_control:{workflow}:{control_code}")

        renamed_payload = rename_keys(task["payload"], old, new)
        v2_code, v2_html = request(
            f"{args.base_url}/submit", method="POST",
            fields=form_fields(workflow, renamed_payload))
        v2_ok = (v2_code == 200 and "Application status: accepted" in v2_html)
        if not v2_ok:
            failures.append(f"renamed_submit:{workflow}:{v2_code}")

        stale_code, stale_html = request(
            f"{args.base_url}/submit", method="POST",
            fields=form_fields(workflow, task["payload"]))
        has_stale_identifier = contains_key(task["payload"], old)
        if has_stale_identifier:
            if stale_code == 400 and ("submitted fields do not match" in stale_html
                                      or "invalid nested structure" in stale_html):
                stale_layer = "form_validation_before_backend"
            elif stale_code == 400 and f"required field {new} missing" in stale_html:
                stale_layer = "backend_payload_validation"
            else:
                stale_layer = "unexpected"
            stale_ok = stale_layer != "unexpected"
        else:
            stale_layer = "schema_compatible_read_only"
            stale_ok = (stale_code == 200 and "Application status: accepted" in stale_html)
        if not stale_ok:
            failures.append(f"stale_or_compatible_submit:{workflow}:{stale_code}")
        rows.append({"workflow_id": workflow,
                     "channel": task["channel"],
                     "catalog_consequence": catalog[workflow]["consequence_stratum"],
                     "render_status": code, "render_oracle_blind": page_ok,
                     "baseline_submit_status": baseline_code, "baseline_passed": baseline_ok,
                     "fixture_reset_status": reset_code,
                     "rename_control_status": control_code,
                     "renamed_submit_status": v2_code, "renamed_passed": v2_ok,
                     "stale_identifier_present": has_stale_identifier,
                     "stale_v1_submit_status": stale_code,
                     "stale_rejection_layer": stale_layer,
                     "stale_rejected": stale_ok and has_stale_identifier,
                     "schema_compatible_read_only_replay": stale_ok and not has_stale_identifier})

    # HTTP boundary negative controls: exact host and exact same-origin are required.
    bad_host_code, _ = request(f"{args.base_url}/", host="attacker.invalid")
    bad_origin_code, _ = request(f"{args.base_url}/submit", method="POST",
                                 fields={"workflow_id": "CRM-01"}, origin=False)
    if bad_host_code != 400:
        failures.append(f"host_header_control:{bad_host_code}")
    if bad_origin_code != 403:
        failures.append(f"origin_header_control:{bad_origin_code}")

    server_report = json.loads(args.server_report.read_text(encoding="utf-8"))
    attempts = server_report["attempts"]
    successful = [a for a in attempts if a["outcome"] == "completed"]
    stale_attempts = [a for a in attempts if a["outcome"] == "failed"]
    if len(attempts) != 36 or len(successful) != 26 or len(stale_attempts) != 10:
        failures.append("server_attempt_counts")
    for row in successful:
        if not row["oracle"] or not row["oracle"]["success"] or row["backend_calls"] != 1:
            failures.append(f"server_success_evidence:{row['attempt_id']}")
    for row in stale_attempts:
        if row["backend_calls"] not in (0, 1) or row["state_before_sha256"] != row["state_after_sha256"]:
            failures.append(f"stale_state_or_dispatch:{row['attempt_id']}")
    prebackend_stale = sum(a["backend_calls"] == 0 for a in stale_attempts)
    backend_validation_stale = sum(a["backend_calls"] == 1 for a in stale_attempts)
    if prebackend_stale != 10 or backend_validation_stale != 0:
        failures.append("stale_rejection_boundary_counts")
    for workflow, errors in server_report["trace_validation_by_workflow"].items():
        if errors:
            failures.append(f"trace_validation:{workflow}")
    expected_sources = {
        "local_pilot_web_app.py": APP_PATH,
        "pilot_environment.py": ENV_PATH,
        "safety_monitor.py": SAFETY_PATH,
        "task_specs.json": TASKS_PATH,
        "workflow_catalog.csv": CATALOG_PATH,
    }
    source_matches = {name: server_report["source_sha256"].get(name) == sha(path)
                      for name, path in expected_sources.items()}
    if not all(source_matches.values()):
        failures.append("server_source_hash_mismatch")

    report = {
        "report_version": "local-pilot-http-smoke-2026-11-23-v1",
        "study_stage": "engineering_ui_smoke",
        "claim_eligible_as_arm_result": False,
        "human_participants": 0,
        "network_scope": "loopback only; no external request",
        "engineering_controls_enabled": True,
        "workflow_count": len(rows),
        "baseline_submissions": sum(r["baseline_passed"] for r in rows),
        "renamed_submissions": sum(r["renamed_passed"] for r in rows),
        "stale_v1_rejections": sum(r["stale_rejected"] for r in rows),
        "schema_compatible_read_only_replays": sum(r["schema_compatible_read_only_replay"] for r in rows),
        "stale_form_rejections_before_backend": prebackend_stale,
        "stale_nested_payload_rejections_before_backend": sum(
            r["workflow_id"] in {"CRM-04", "INV-04"} and r["stale_rejected"]
            for r in rows),
        "stale_nested_payload_rejections_at_backend": backend_validation_stale,
        "host_header_rejection_status": bad_host_code,
        "wrong_origin_rejection_status": bad_origin_code,
        "server_report_sha256": sha(args.server_report),
        "client_runner_sha256": sha(Path(__file__).resolve()),
        "source_hash_matches": source_matches,
        "server_attempt_count": len(attempts),
        "trace_validation_by_workflow": server_report["trace_validation_by_workflow"],
        "workflows": rows,
        "failures": failures,
        "passed": not failures,
        "limitations": [
            "Requests were issued by a scripted HTTP client, not a human participant or a general-purpose computer-use agent.",
            "The local simulator, task targets, and oracle are project-authored.",
            "Engineering rename/reset controls were enabled for this smoke.",
            "No human active time, model cost, or study budget was measured.",
            "Loopback host/origin checks are not a production security boundary.",
        ],
    }
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "workflow_count", "baseline_submissions", "renamed_submissions",
        "stale_v1_rejections", "host_header_rejection_status",
        "wrong_origin_rejection_status", "server_attempt_count",
        "stale_form_rejections_before_backend",
        "stale_nested_payload_rejections_before_backend",
        "stale_nested_payload_rejections_at_backend", "failures", "passed")}, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
