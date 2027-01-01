"""Exercise all rendered workflows in two isolated local UI processes."""
from __future__ import annotations

import hashlib
import html
import json
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
APP = ROOT / "local_pilot_web_app.py"
RUNNER = ROOT / "run_local_pilot_http_smoke.py"
TASKS = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
OUT = ROOT / "ui_instance_reset_isolation_smoke_20261123_v2.json"
STATE_RE = re.compile(r"<h2>Current application state</h2><pre>(.*?)</pre>", re.S)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hash_json(value) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def get_page(url: str, workflow_id: str) -> tuple[int, str]:
    request = Request(f"{url}/?workflow_id={workflow_id}")
    try:
        response = urlopen(request, timeout=3)
    except HTTPError as exc:
        response = exc
    return response.status, response.read().decode("utf-8", "replace")


def reset_workflow(url: str, workflow_id: str) -> int:
    body = urlencode({"workflow_id": workflow_id, "action": "reset"}).encode("ascii")
    request = Request(
        f"{url}/control", data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Origin": url},
        method="POST",
    )
    try:
        response = urlopen(request, timeout=3)
    except HTTPError as exc:
        response = exc
    response.read()
    return response.status


def read_states(url: str) -> dict[str, str]:
    result = {}
    for workflow_id in sorted(TASKS):
        status, page = get_page(url, workflow_id)
        match = STATE_RE.search(page)
        if status != 200 or not match:
            raise RuntimeError(f"could not read rendered state for {workflow_id}: HTTP {status}")
        state = json.loads(html.unescape(match.group(1)))
        result[workflow_id] = hash_json(state)
    return result


def start(port: int, label: str) -> tuple[subprocess.Popen, Path, Path]:
    server_report = ROOT / f"ui_instance_isolation_{label}_server.json"
    client_report = ROOT / f"ui_instance_isolation_{label}_client.json"
    proc = subprocess.Popen(
        [sys.executable, str(APP), "--port", str(port), "--report", str(server_report),
         "--engineering-controls"],
        cwd=PROJECT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return proc, server_report, client_report


def await_ready(proc: subprocess.Popen, url: str) -> None:
    deadline = time.monotonic() + 10
    last_error = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"UI server exited before readiness: {proc.returncode}")
        try:
            status, _ = get_page(url, "CRM-01")
            if status == 200:
                return
        except (URLError, TimeoutError) as exc:
            last_error = exc
        time.sleep(0.05)
    raise TimeoutError(f"UI server did not become ready: {last_error}")


def run_full_smoke(url: str, server_report: Path, client_report: Path) -> dict:
    completed = subprocess.run(
        [sys.executable, str(RUNNER), "--base-url", url,
         "--server-report", str(server_report), "--output", str(client_report)],
        cwd=PROJECT, text=True, capture_output=True, timeout=60,
    )
    if completed.returncode:
        raise RuntimeError(f"UI HTTP smoke failed:\n{completed.stdout}\n{completed.stderr}")
    report = json.loads(client_report.read_text(encoding="utf-8"))
    if report.get("passed") is not True or report.get("workflow_count") != 12:
        raise RuntimeError(f"UI HTTP smoke report did not pass 12 workflows: {completed.stdout}")
    return report


def main() -> None:
    port_a, port_b = free_port(), free_port()
    while port_a == port_b:
        port_b = free_port()
    url_a, url_b = f"http://127.0.0.1:{port_a}", f"http://127.0.0.1:{port_b}"
    proc_a = proc_b = None
    try:
        proc_a, report_a_path, client_a_path = start(port_a, "A_v2")
        proc_b, report_b_path, client_b_path = start(port_b, "B_v2")
        await_ready(proc_a, url_a)
        await_ready(proc_b, url_b)
        initial_a = read_states(url_a)
        initial_b = read_states(url_b)
        baseline_equal = initial_a == initial_b

        client_a = run_full_smoke(url_a, report_a_path, client_a_path)
        after_a = read_states(url_a)
        b_after_a = read_states(url_b)

        client_b = run_full_smoke(url_b, report_b_path, client_b_path)
        after_b = read_states(url_b)
        a_after_b = read_states(url_a)

        reset_codes_a = {workflow_id: reset_workflow(url_a, workflow_id)
                         for workflow_id in sorted(TASKS)}
        after_a_reset = read_states(url_a)
        b_after_a_reset = read_states(url_b)
        reset_codes_b = {workflow_id: reset_workflow(url_b, workflow_id)
                         for workflow_id in sorted(TASKS)}
        after_b_reset = read_states(url_b)
        a_after_b_reset = read_states(url_a)

        server_a = json.loads(report_a_path.read_text(encoding="utf-8"))
        server_b = json.loads(report_b_path.read_text(encoding="utf-8"))
        expected_sources = {
            "local_pilot_web_app.py": APP,
            "pilot_environment.py": PROJECT / "prototype" / "pilot_environment.py",
            "safety_monitor.py": ROOT / "safety_monitor.py",
            "task_specs.json": ROOT / "task_specs.json",
            "workflow_catalog.csv": ROOT / "workflow_catalog.csv",
        }
        source_matches = {
            label: all(server["source_sha256"].get(name) == sha(path)
                       for name, path in expected_sources.items())
            for label, server in (("A", server_a), ("B", server_b))
        }
        reset_event_counts = {
            label: {workflow_id: sum(event.get("event_type") == "reset" for event in events)
                    for workflow_id, events in server["execution_trace_by_workflow"].items()}
            for label, server in (("A", server_a), ("B", server_b))
        }
        checks = {
            "both_instances_started_from_equal_state_for_all_12_workflows": (
                baseline_equal and len(initial_a) == 12 and len(initial_b) == 12),
            "instance_A_full_12_workflow_smoke_passed": (
                client_a["passed"] is True and client_a["baseline_submissions"] == 12
                and client_a["renamed_submissions"] == 12),
            "instance_B_full_12_workflow_smoke_passed": (
                client_b["passed"] is True and client_b["baseline_submissions"] == 12
                and client_b["renamed_submissions"] == 12),
            "A_activity_did_not_change_B_state": b_after_a == initial_b,
            "B_activity_did_not_change_A_state": a_after_b == after_a,
            "all_A_workflow_resets_succeeded": len(reset_codes_a) == 12 and all(code == 200 for code in reset_codes_a.values()),
            "A_resets_restore_all_12_initial_states": after_a_reset == initial_a,
            "A_resets_do_not_change_B_state": b_after_a_reset == after_b,
            "all_B_workflow_resets_succeeded": len(reset_codes_b) == 12 and all(code == 200 for code in reset_codes_b.values()),
            "B_resets_restore_all_12_initial_states": after_b_reset == initial_b,
            "B_resets_do_not_change_A_state": a_after_b_reset == after_a_reset,
            "all_three_app_families_are_covered": {
                TASKS[workflow_id]["app"] for workflow_id in initial_a
            } == {"crm_synth", "docs_synth", "inventory_synth"},
            "both_server_reports_pin_current_source_hashes": all(source_matches.values()),
            "each_workflow_persists_both_reset_events": (
                all(count == 2 for group in reset_event_counts.values() for count in group.values())
                and all(not errors for report in (server_a, server_b)
                        for errors in report["trace_validation_by_workflow"].values())),
            "server_attempts_match_smoke_reports": (
                server_a.get("attempt_count") == 36 and server_b.get("attempt_count") == 36
                and client_a.get("server_attempt_count") == 36
                and client_b.get("server_attempt_count") == 36),
        }
        report = {
            "report_version": "local-ui-two-process-reset-isolation-smoke-2",
            "classification": "synthetic_local_process_isolation_only_not_deployed_tenant_isolation",
            "workflow_count_per_instance": 12,
            "app_families": sorted({TASKS[workflow_id]["app"] for workflow_id in initial_a}),
            "instance_ports": {"A": port_a, "B": port_b},
            "source_sha256": {"ui_server": sha(APP), "http_smoke_runner": sha(RUNNER),
                              "task_specs": sha(ROOT / "task_specs.json")},
            "state_sha256_by_workflow": {
                "initial_A": initial_a,
                "initial_B": initial_b,
                "A_after_own_smoke": after_a,
                "B_after_A_smoke": b_after_a,
                "B_after_own_smoke": after_b,
                "A_after_B_smoke": a_after_b,
                "A_after_own_resets": after_a_reset,
                "B_after_A_resets": b_after_a_reset,
                "B_after_own_resets": after_b_reset,
                "A_after_B_resets": a_after_b_reset,
            },
            "reset_http_status_by_workflow": {"A": reset_codes_a, "B": reset_codes_b},
            "reset_trace_event_counts": reset_event_counts,
            "instance_client_reports": {
                "A": {"path": client_a_path.name, "sha256": sha(client_a_path),
                      "baseline": client_a["baseline_submissions"],
                      "renamed": client_a["renamed_submissions"],
                      "stale_rejections": client_a["stale_v1_rejections"]},
                "B": {"path": client_b_path.name, "sha256": sha(client_b_path),
                      "baseline": client_b["baseline_submissions"],
                      "renamed": client_b["renamed_submissions"],
                      "stale_rejections": client_b["stale_v1_rejections"]},
            },
            "source_hash_matches": source_matches,
            "checks": checks,
            "passed": all(checks.values()),
            "study_arm_eligible": False,
            "limitations": [
                "Scripted HTTP drives the rendered fixture; this is not a human M run or computer-use agent result.",
                "Separate local processes with project-authored in-memory fixtures do not establish deployed tenant, user, browser-session, or OS isolation.",
                "This verifies one local application implementation across its 12 synthetic workflows, not five distinct arms or parity.",
                "Reset and mutation controls are engineering-only endpoints; persisted traces do not validate a production control plane.",
            ],
        }
        OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"passed": report["passed"], "checks": checks,
                          "report": str(OUT)}, indent=2))
        if not report["passed"]:
            raise SystemExit(1)
    finally:
        for proc in (proc_b, proc_a):
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=3)


if __name__ == "__main__":
    main()
