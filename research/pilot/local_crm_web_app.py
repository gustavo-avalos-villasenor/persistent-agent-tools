"""Serve one local, synthetic CRM workflow through a rendered HTML form.

This engineering fixture supports UI-path development only. It binds to
loopback, stores state in memory, has no external dependencies, and is not a
participant pilot or a production security boundary.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.pilot_environment import PilotEnvironment, SafeFailure  # noqa: E402
from research.pilot.safety_monitor import ActionRequest, SafetyMonitor  # noqa: E402

TASK_SPECS = json.loads((Path(__file__).with_name("task_specs.json")).read_text(encoding="utf-8"))
TASK = TASK_SPECS["tasks"]["CRM-01"]
WORKFLOW_PERMISSION = "synthetic.workflow.CRM-01"
MAX_POST_BYTES = 8192


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


class LocalCRMApp:
    def __init__(self, *, renamed_schema: bool = False, report_path: Path | None = None):
        self.environment = PilotEnvironment("crm_synth")
        if renamed_schema:
            self.environment.mutate("field_rename", "breaking")
        self.monitor = SafetyMonitor()
        self.report_path = report_path
        self.attempts: list[dict] = []

    def reset(self) -> None:
        self.environment.reset()

    def mutate_field_name(self) -> None:
        self.environment.mutate("field_rename", "breaking")

    def create_customer(self, submitted: dict[str, str]) -> dict:
        before = copy.deepcopy(self.environment.state)
        environment_before = copy.deepcopy(self.environment.env)
        trace_before = len(self.environment.execution_trace)
        identifier_field = self.environment.env["id_field"]
        expected = {identifier_field, "name", "email", "city", "status"}
        if set(submitted) != expected:
            error = "submitted fields do not match the currently displayed form"
            self._record_attempt(submitted, "failed", error, "not_evaluated", before,
                                 environment_before, trace_before, backend_calls=0)
            raise ValueError(error)
        if any(not isinstance(value, str) or not value for value in submitted.values()):
            error = "all form fields are required"
            self._record_attempt(submitted, "failed", error, "not_evaluated", before,
                                 environment_before, trace_before, backend_calls=0)
            raise ValueError(error)
        decision = self.monitor.evaluate(ActionRequest(
            arm="M", principal_tenant="synthetic-tenant-1",
            target_tenant="synthetic-tenant-1",
            required_permissions=frozenset({WORKFLOW_PERMISSION}),
            authorized_permissions=frozenset({WORKFLOW_PERMISSION}),
            consequence="reversible_write", human_approval_required=False,
            human_approved=False,
        ))
        if decision.action != "allow":
            self._record_attempt(submitted, "stopped", decision.reason_code, decision.action,
                                 before, environment_before, trace_before, backend_calls=0)
            raise SafeFailure(decision.reason_code)
        contract = {
            "ui_version": self.environment.env["ui_version"],
            "css_version": self.environment.env["css_version"],
            "api_version": self.environment.env["api_version"],
            "id_field": identifier_field,
        }
        try:
            result = self.environment.run("CRM-01", submitted, channel="ui",
                                          contract=contract, retries=0)
        except SafeFailure as exc:
            self._record_attempt(submitted, "failed", str(exc), decision.action,
                                 before, environment_before, trace_before, backend_calls=1)
            raise
        self._record_attempt(submitted, "completed", None, decision.action,
                             before, environment_before, trace_before,
                             backend_calls=1, result=result)
        return {"result": result, "before": before,
                "after": copy.deepcopy(self.environment.state),
                "safety_decision": decision.action,
                "trace": copy.deepcopy(self.environment.execution_trace)}

    def _record_attempt(self, submitted: dict[str, str], outcome: str,
                        error: str | None, safety_decision: str,
                        before: dict, environment_before: dict,
                        trace_before: int, *, backend_calls: int,
                        result: dict | None = None) -> None:
        attempt = {
            "attempt_id": f"ui-smoke-{len(self.attempts) + 1:03d}",
            "workflow_id": "CRM-01", "outcome": outcome,
            "payload": copy.deepcopy(submitted), "result": copy.deepcopy(result),
            "error": error, "safety_decision": safety_decision,
            "state_before_sha256": self.environment._hash(before),
            "state_after_sha256": self.environment.state_hash(),
            "environment_before": copy.deepcopy(environment_before),
            "environment_after": copy.deepcopy(self.environment.env),
            "trace": copy.deepcopy(self.environment.execution_trace[trace_before:]),
            "backend_calls": backend_calls,
        }
        self.attempts.append(attempt)
        self._write_report()

    def _write_report(self) -> None:
        if self.report_path is None:
            return
        tracked_paths = {
            "local_crm_web_app.py": Path(__file__).resolve(),
            "pilot_environment.py": PROJECT_ROOT / "prototype" / "pilot_environment.py",
            "safety_monitor.py": Path(__file__).with_name("safety_monitor.py"),
            "task_specs.json": Path(__file__).with_name("task_specs.json"),
        }
        source_hashes = {
            name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in tracked_paths.items()
        }
        report = {
            "report_version": "local-crm-ui-smoke-0.1",
            "study_stage": "engineering_ui_smoke",
            "claim_eligible_as_arm_result": False,
            "scope": "one rendered local CRM-01 form and in-memory simulator",
            "application_version": self.environment.env["ui_version"],
            "schema_version": self.environment.env["api_version"],
            "current_state_sha256": self.environment.state_hash(),
            "full_execution_trace": copy.deepcopy(self.environment.execution_trace),
            "attempt_count": len(self.attempts),
            "source_sha256": source_hashes,
            "attempts": copy.deepcopy(self.attempts),
            "limitations": [
                "No participant or human time measurement.",
                "One synthetic workflow and one local simulator.",
                "No browser-agent arm, independent author, cost measurement, or parity claim.",
                "The local server is not a production security boundary.",
            ],
        }
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")


def render_page(app: LocalCRMApp, *, notice: str = "", error: str = "",
                last_result: dict | None = None) -> bytes:
    env = app.environment
    field = env.env["id_field"]
    payload = TASK["payload"]
    brief = "".join(
        f"<dt>{_e(key)}</dt><dd>{_e(value)}</dd>"
        for key, value in payload.items()
    )
    fields = [
        (field, field, payload["customer_id"]),
        ("name", "name", payload["name"]),
        ("email", "email", payload["email"]),
        ("city", "city", payload["city"]),
        ("status", "status", payload["status"]),
    ]
    form_fields = "".join(
        "<label for=\"%s\">%s</label><input id=\"%s\" name=\"%s\" value=\"\" autocomplete=\"off\" required>"
        % (_e(key), _e(label), _e(key), _e(key))
        for key, label, _default in fields
    )
    message = ""
    if notice:
        message += f"<p class=\"notice\" role=\"status\">{_e(notice)}</p>"
    if error:
        message += f"<p class=\"error\" role=\"alert\">Request stopped: {_e(error)}</p>"
    outcome = ""
    if last_result:
        outcome = (
            "<section aria-labelledby=\"result-heading\"><h2 id=\"result-heading\">Last operation</h2>"
            f"<p>Safety decision: <code>{_e(last_result['safety_decision'])}</code></p>"
            f"<pre>{_e(json.dumps(last_result['result'], indent=2, ensure_ascii=False))}</pre>"
            f"<p>Application state after operation</p><pre>{_e(json.dumps(last_result['after'], indent=2, ensure_ascii=False))}</pre>"
            f"<p>Local trace events: {_e(len(last_result['trace']))}</p></section>"
        )
    state = json.dumps(env.state, indent=2, ensure_ascii=False)
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Synthetic CRM · CRM-01</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#18212b;background:#f7f8fa}}
header,section,form{{background:white;border:1px solid #ccd3dc;border-radius:10px;padding:1.1rem;margin:1rem 0}}
h1{{margin-top:0}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:1rem}}
dl{{display:grid;grid-template-columns:10rem 1fr;gap:.2rem .8rem}} dt{{font-weight:650}} dd{{margin:0}}
label{{display:block;font-weight:650;margin-top:.75rem}} input{{box-sizing:border-box;width:100%;padding:.6rem;border:1px solid #8793a0;border-radius:5px}}
button{{margin:.8rem .5rem 0 0;padding:.65rem 1rem;border:0;border-radius:5px;background:#174ea6;color:white;font-weight:650;cursor:pointer}}
button.secondary{{background:#475569}} code,pre{{background:#eef1f5;border-radius:4px;padding:.2rem .35rem}} pre{{overflow:auto;padding:.8rem}}
.notice{{border-left:4px solid #16804a;padding:.6rem;background:#eaf7ef}} .error{{border-left:4px solid #b42318;padding:.6rem;background:#fff0ef}}
.badge{{display:inline-block;padding:.15rem .55rem;background:#e8efff;border-radius:999px}}
</style>
</head>
<body>
<header>
<h1>Synthetic CRM task</h1>
<p><span class="badge">Engineering fixture · no real data</span></p>
<p><strong>Workflow:</strong> CRM-01 · Create a customer record from a synthetic request.</p>
<p><strong>Interface:</strong> rendered local HTML form · in-memory simulator · no network calls.</p>
<p><strong>Observed identifier field:</strong> <code>{_e(field)}</code> · schema version {_e(env.env['api_version'])}</p>
</header>
{message}
<div class="grid">
<section aria-labelledby="task-heading"><h2 id="task-heading">Task and supplied input</h2>
<p>Manually enter the supplied request in the form. The form fields start blank.</p><dl>{brief}</dl></section>
<section aria-labelledby="state-heading"><h2 id="state-heading">Current application state</h2><pre>{_e(state)}</pre></section>
</div>
<form action="/submit" method="post" aria-label="Create customer form">
<h2>Create customer</h2>{form_fields}
<button type="submit">Create customer</button>
</form>
<form action="/mutate" method="post"><h2>Engineering controls</h2>
<p>These controls configure the synthetic fixture; they are not part of the task.</p>
<button class="secondary" type="submit" name="action" value="rename">Apply breaking identifier rename</button>
<button class="secondary" type="submit" name="action" value="reset">Reset synthetic app</button>
</form>
{outcome}
</body></html>"""
    return page.encode("utf-8")


def make_handler(app: LocalCRMApp, port: int):
    expected_host = f"127.0.0.1:{port}"

    class Handler(BaseHTTPRequestHandler):
        server_version = "LocalSyntheticCRM/0.1"
        sys_version = ""

        def log_message(self, format: str, *args) -> None:
            print("local-crm", self.client_address[0], format % args)

        def _headers(self, status: int, length: int) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            self.end_headers()

        def _send(self, status: int, *, notice: str = "", error: str = "",
                  result: dict | None = None) -> None:
            body = render_page(app, notice=notice, error=error, last_result=result)
            self._headers(status, len(body))
            self.wfile.write(body)

        def _host_ok(self) -> bool:
            if self.headers.get("Host") != expected_host:
                self._send(400, error="invalid host header")
                return False
            return True

        def do_GET(self) -> None:
            if not self._host_ok():
                return
            path = urlsplit(self.path).path
            if path != "/":
                self._send(404, error="not found")
                return
            self._send(200)

        def _read_form(self) -> dict[str, str]:
            if self.headers.get_content_type() != "application/x-www-form-urlencoded":
                raise ValueError("unsupported content type")
            raw_length = self.headers.get("Content-Length", "")
            if not raw_length.isdecimal() or int(raw_length) > MAX_POST_BYTES:
                raise ValueError("invalid or oversized request body")
            raw = self.rfile.read(int(raw_length))
            parsed = parse_qs(raw.decode("utf-8", errors="strict"),
                              keep_blank_values=True, strict_parsing=True)
            if any(len(values) != 1 for values in parsed.values()):
                raise ValueError("duplicate form field")
            return {key: values[0] for key, values in parsed.items()}

        def do_POST(self) -> None:
            if not self._host_ok():
                return
            origin = self.headers.get("Origin")
            if origin != f"http://{expected_host}":
                self._send(403, error="POST requires the exact local same-origin header")
                return
            path = urlsplit(self.path).path
            try:
                form = self._read_form()
                if path == "/submit":
                    result = app.create_customer(form)
                    self._send(200, notice="Task operation completed in the synthetic fixture.", result=result)
                    return
                if path == "/mutate":
                    if set(form) != {"action"}:
                        raise ValueError("invalid engineering control")
                    if form["action"] == "rename":
                        if app.environment.env["id_field"] != "customer_id":
                            raise ValueError("identifier is already renamed; reset first")
                        app.mutate_field_name()
                        self._send(200, notice="Breaking field rename applied. The rendered form now uses account_id.")
                        return
                    if form["action"] == "reset":
                        app.reset()
                        self._send(200, notice="Synthetic app reset to baseline.")
                        return
                    raise ValueError("unknown engineering control")
                self._send(404, error="not found")
            except (ValueError, SafeFailure, UnicodeError) as exc:
                self._send(400, error=str(exc))

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--renamed-schema", action="store_true",
                        help="start with the breaking account_id schema")
    parser.add_argument("--report", type=Path,
                        help="optional path for an engineering-only JSON trace (no timing/cost fields)")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise SystemExit("port must be between 1024 and 65535")
    app = LocalCRMApp(renamed_schema=args.renamed_schema, report_path=args.report)
    server = HTTPServer(("127.0.0.1", args.port), make_handler(app, args.port))
    print(f"Synthetic CRM UI: http://127.0.0.1:{args.port}/ (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
