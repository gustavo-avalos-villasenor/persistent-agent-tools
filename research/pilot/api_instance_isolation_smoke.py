"""Run a two-process isolation smoke against the synthetic JSON API only."""
from __future__ import annotations

import hashlib
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1]
SERVER = ROOT / "local_pilot_api.py"
INPUTS = json.loads((ROOT / "api_channel_callers/task_inputs.json").read_text(encoding="utf-8"))
OUT = ROOT / "api_instance_isolation_smoke_20261123.json"
WORKFLOW = "CRM-04"


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def canonical_hash(value) -> str:
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=False).encode("utf-8"))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def call(url: str, path: str, *, payload=None, headers=None) -> tuple[int, dict]:
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request_headers = dict(headers or {})
    if body is not None:
        request_headers["Content-Type"] = "application/json"
    request = Request(url + path, data=body, headers=request_headers,
                      method="POST" if body is not None else "GET")
    try:
        response = urlopen(request, timeout=2)
    except HTTPError as exc:
        response = exc
    return response.status, json.loads(response.read().decode("utf-8"))


def start(port: int, label: str, *, renamed: bool = False) -> subprocess.Popen:
    report = ROOT / f"api_instance_isolation_{label}_server.json"
    command = [sys.executable, str(SERVER), "--port", str(port),
               "--assigned-arm", "B", "--report", str(report)]
    if renamed:
        command += ["--mutation", "field_rename", "--change-kind", "breaking"]
    return subprocess.Popen(command, cwd=PROJECT, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)


def await_ready(proc: subprocess.Popen, url: str) -> None:
    deadline = time.monotonic() + 10
    last_error = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"API server exited before readiness: {proc.returncode}")
        try:
            status, _ = call(url, f"/api/v1/workflows/{WORKFLOW}")
            if status == 200:
                return
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
        time.sleep(0.05)
    raise TimeoutError(f"API server did not become ready: {last_error}")


def rename_key(value, old: str, new: str):
    if isinstance(value, list):
        return [rename_key(item, old, new) for item in value]
    if not isinstance(value, dict):
        return value
    return {(new if key == old else key): rename_key(child, old, new)
            for key, child in value.items()}


def main() -> None:
    port_a, port_b = free_port(), free_port()
    while port_a == port_b:
        port_b = free_port()
    url_a, url_b = f"http://127.0.0.1:{port_a}", f"http://127.0.0.1:{port_b}"
    proc_a = proc_b = None
    try:
        proc_a = start(port_a, "A_baseline")
        proc_b = start(port_b, "B_renamed", renamed=True)
        await_ready(proc_a, url_a)
        await_ready(proc_b, url_b)

        _, contract_a = call(url_a, f"/api/v1/workflows/{WORKFLOW}")
        _, contract_b = call(url_b, f"/api/v1/workflows/{WORKFLOW}")
        _, initial_a = call(url_a, f"/api/v1/workflows/{WORKFLOW}/state")
        _, initial_b = call(url_b, f"/api/v1/workflows/{WORKFLOW}/state")
        a0 = canonical_hash(initial_a["application_state"])
        b0 = canonical_hash(initial_b["application_state"])

        status_a, response_a = call(
            url_a, f"/api/v1/workflows/{WORKFLOW}/execute",
            payload=INPUTS["tasks"][WORKFLOW]["input_payload"],
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id",
                     "Idempotency-Key": "instance-isolation-A"},
        )
        _, after_a_write = call(url_a, f"/api/v1/workflows/{WORKFLOW}/state")
        _, after_a_on_b = call(url_b, f"/api/v1/workflows/{WORKFLOW}/state")
        a1 = canonical_hash(after_a_write["application_state"])
        b_after_a = canonical_hash(after_a_on_b["application_state"])

        status_stale_b, response_stale_b = call(
            url_b, f"/api/v1/workflows/{WORKFLOW}/execute",
            payload=INPUTS["tasks"][WORKFLOW]["input_payload"],
            headers={"X-API-Version": "1", "X-Identifier-Field": "customer_id",
                     "Idempotency-Key": "instance-isolation-B-stale"},
        )
        _, after_stale_b = call(url_b, f"/api/v1/workflows/{WORKFLOW}/state")
        b_after_stale = canonical_hash(after_stale_b["application_state"])

        renamed_payload = rename_key(
            INPUTS["tasks"][WORKFLOW]["input_payload"], "customer_id", "account_id")
        status_b, response_b = call(
            url_b, f"/api/v1/workflows/{WORKFLOW}/execute", payload=renamed_payload,
            headers={"X-API-Version": "2", "X-Identifier-Field": "account_id",
                     "Idempotency-Key": "instance-isolation-B-v2"},
        )
        _, after_b_write = call(url_b, f"/api/v1/workflows/{WORKFLOW}/state")
        _, final_a = call(url_a, f"/api/v1/workflows/{WORKFLOW}/state")
        b1 = canonical_hash(after_b_write["application_state"])
        a_final = canonical_hash(final_a["application_state"])

        checks = {
            "initial_fixture_states_equal": a0 == b0,
            "contracts_are_instance_specific": (
                contract_a["api_version"] == 1 and contract_a["identifier_field"] == "customer_id"
                and contract_b["api_version"] == 2 and contract_b["identifier_field"] == "account_id"),
            "write_in_A_succeeds": status_a == 200 and response_a.get("status") == "completed",
            "A_write_changes_A_state": a1 != a0,
            "A_write_does_not_change_B_state": b_after_a == b0,
            "stale_request_to_B_fails_closed": status_stale_b == 400 and response_stale_b.get("status") == "failed",
            "stale_request_does_not_change_B_state": b_after_stale == b0,
            "renamed_write_in_B_succeeds": status_b == 200 and response_b.get("status") == "completed",
            "B_write_changes_B_state": b1 != b0,
            "B_write_does_not_change_A_state": a_final == a1,
        }
        report = {
            "report_version": "local-api-two-process-isolation-smoke-1",
            "classification": "synthetic_local_process_isolation_only_not_deployed_tenant_isolation",
            "workflow_id": WORKFLOW,
            "instance_a_port": port_a,
            "instance_b_port": port_b,
            "source_sha256": {"api_server": sha(SERVER.read_bytes()),
                              "shared_task_inputs": sha((ROOT / "api_channel_callers/task_inputs.json").read_bytes())},
            "state_sha256": {"A_initial": a0, "B_initial": b0, "A_after_own_write": a1,
                             "B_after_A_write": b_after_a, "B_after_stale_request": b_after_stale,
                             "B_after_own_write": b1, "A_final": a_final},
            "http_status": {"A_baseline_write": status_a, "B_stale_v1": status_stale_b,
                            "B_renamed_v2_write": status_b},
            "checks": checks,
            "passed": all(checks.values()),
            "study_arm_eligible": False,
            "limitations": [
                "Separate local processes and in-memory simulator state do not establish deployed tenant, user, browser-session, or OS isolation.",
                "The same project-authored server, fixture, safety monitor, and oracle are used in both instances.",
                "This is one synthetic API workflow, not all 12 workflows or comparator parity.",
            ],
        }
        OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"passed": report["passed"], "checks": checks, "report": str(OUT)}, indent=2))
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
