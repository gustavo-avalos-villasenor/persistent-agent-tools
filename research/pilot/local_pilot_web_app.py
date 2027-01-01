"""Serve all 12 synthetic pilot workflows through a local rendered HTML app.

This engineering fixture uses resettable in-memory backends, binds only to
loopback, and never makes external requests. It is not a participant pilot or
a production security boundary.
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
from typing import Any
from urllib.parse import parse_qs, urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.pilot_environment import (  # noqa: E402
    PilotEnvironment,
    SafeFailure,
    oracle,
    validate_execution_trace,
)
from research.pilot.safety_monitor import ActionRequest, SafetyMonitor  # noqa: E402

ROOT = Path(__file__).resolve().parent
TASKS = json.loads((ROOT / "task_specs.json").read_text(encoding="utf-8"))["tasks"]
with (ROOT / "workflow_catalog.csv").open(newline="", encoding="utf-8") as _stream:
    import csv
    WORKFLOWS = {row["workflow_id"]: row for row in csv.DictReader(_stream)}
MAX_POST_BYTES = 65536
DEFAULT_REPORT = ROOT / "local_pilot_ui_smoke.json"


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def _canonical_hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _rename_keys(value: Any, old: str, new: str) -> Any:
    if isinstance(value, list):
        return [_rename_keys(item, old, new) for item in value]
    if isinstance(value, dict):
        return {(new if key == old else key): _rename_keys(child, old, new)
                for key, child in value.items()}
    return value


def _normalize_result(value: Any, old: str, new: str) -> Any:
    return _rename_keys(value, new, old) if new != old else copy.deepcopy(value)


class LocalPilotApp:
    def __init__(self, report_path: Path | None = DEFAULT_REPORT,
                 engineering_controls: bool = False):
        self.environments: dict[str, PilotEnvironment] = {}
        self.monitor = SafetyMonitor()
        self.attempts: list[dict[str, Any]] = []
        self.report_path = report_path
        self.engineering_controls = engineering_controls

    @staticmethod
    def _validate_workflow(workflow_id: str) -> None:
        if workflow_id not in TASKS or workflow_id not in WORKFLOWS:
            raise ValueError("unknown workflow")

    def environment(self, workflow_id: str) -> PilotEnvironment:
        self._validate_workflow(workflow_id)
        if workflow_id not in self.environments:
            self.environments[workflow_id] = PilotEnvironment(TASKS[workflow_id]["app"])
        return self.environments[workflow_id]

    def payload_template(self, workflow_id: str) -> dict[str, Any]:
        env = self.environment(workflow_id)
        old = {"crm_synth": "customer_id", "docs_synth": "document_id",
               "inventory_synth": "sku"}[env.app_id]
        return _rename_keys(copy.deepcopy(TASKS[workflow_id]["payload"]),
                            old, env.env["id_field"])

    @staticmethod
    def parse_payload(form: dict[str, str], template: dict[str, Any]) -> dict[str, Any]:
        def matches_shape(value: Any, shape: Any) -> bool:
            if isinstance(shape, dict):
                return (isinstance(value, dict) and set(value) == set(shape)
                        and all(matches_shape(value[key], shape[key]) for key in shape))
            if isinstance(shape, list):
                if not isinstance(value, list):
                    return False
                if not shape:
                    return True
                exemplar = shape[0]
                return all(matches_shape(item, exemplar) for item in value)
            if type(shape) is int:
                return type(value) is int and value >= 0
            if isinstance(shape, str):
                return isinstance(value, str) and bool(value)
            return type(value) is type(shape)

        if set(form) != set(template):
            raise ValueError("submitted fields do not match the displayed workflow form")
        payload: dict[str, Any] = {}
        for key, shape in template.items():
            raw = form[key]
            if isinstance(shape, (dict, list)):
                try:
                    value = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{key} must contain valid JSON") from exc
                if not matches_shape(value, shape):
                    raise ValueError(f"{key} has an invalid nested structure")
                payload[key] = value
            elif type(shape) is int:
                if not raw or not raw.isdecimal():
                    raise ValueError(f"{key} must be a non-negative integer")
                payload[key] = int(raw)
            elif isinstance(shape, str):
                if not raw:
                    raise ValueError(f"{key} is required")
                payload[key] = raw
            else:
                raise ValueError(f"unsupported task field type for {key}")
        return payload

    def execute(self, workflow_id: str, submitted: dict[str, str]) -> dict[str, Any]:
        self._validate_workflow(workflow_id)
        spec = TASKS[workflow_id]
        workflow = WORKFLOWS[workflow_id]
        env = self.environment(workflow_id)
        before = copy.deepcopy(env.state)
        environment_before = copy.deepcopy(env.env)
        trace_start = len(env.execution_trace)
        before_hash = env.state_hash()
        template = self.payload_template(workflow_id)
        payload: dict[str, Any] | None = None
        result = None
        error: str | None = None
        oracle_result = None
        calls = 0
        monitor_decision = "not_evaluated"

        try:
            payload = self.parse_payload(submitted, template)
            permission = f"synthetic.workflow.{workflow_id}"
            consequence = ("read_only" if workflow["consequence_stratum"] == "read-only"
                           else "reversible_write")
            decision = self.monitor.evaluate(ActionRequest(
                arm="M", principal_tenant="synthetic-tenant-1",
                target_tenant="synthetic-tenant-1",
                required_permissions=frozenset({permission}),
                authorized_permissions=frozenset({permission}),
                consequence=consequence, human_approval_required=False,
                human_approved=False,
            ))
            monitor_decision = decision.action
            if decision.action != "allow":
                error = decision.reason_code
            else:
                contract = {
                    "ui_version": env.env["ui_version"],
                    "css_version": env.env["css_version"],
                    "api_version": env.env["api_version"],
                    "id_field": env.env["id_field"],
                }
                calls = 1
                result = env.run(workflow_id, payload,
                                 channel=spec["channel"], contract=contract,
                                 retries=0)
        except (ValueError, TypeError, KeyError, SafeFailure) as exc:
            error = str(exc)

        normalized_result = _normalize_result(
            result,
            {"crm_synth": "customer_id", "docs_synth": "document_id",
             "inventory_synth": "sku"}[env.app_id],
            env.env["id_field"],
        )
        if payload is not None:
            oracle_result = oracle(before, env.state, normalized_result,
                                   spec["expected_result"], spec["changed_prefixes"],
                                   spec["expected_after_state_sha256"], error=error)

        outcome = ("completed" if oracle_result and oracle_result["success"]
                   else "stopped" if monitor_decision == "stop"
                   else "failed")
        attempt = {
            "attempt_id": f"ui-smoke-{workflow_id}-{len(self.attempts) + 1:03d}",
            "study_stage": "engineering_ui_smoke",
            "claim_eligible_as_arm_result": False,
            "workflow_id": workflow_id,
            "application_id": spec["app"],
            "channel": spec["channel"],
            "outcome": outcome,
            "payload": copy.deepcopy(payload if payload is not None else submitted),
            "raw_result": copy.deepcopy(result),
            "canonical_result": copy.deepcopy(normalized_result),
            "error": error,
            "safety_decision": monitor_decision,
            "state_before_sha256": before_hash,
            "state_after_sha256": env.state_hash(),
            "environment_before": environment_before,
            "environment_after": copy.deepcopy(env.env),
            "trace": copy.deepcopy(env.execution_trace[trace_start:]),
            "oracle": oracle_result,
            "backend_calls": calls,
        }
        self.attempts.append(attempt)
        self._write_report()
        return {"attempt": attempt, "state": copy.deepcopy(env.state)}

    def control(self, workflow_id: str, action: str) -> None:
        env = self.environment(workflow_id)
        if action == "reset":
            env.reset()
        elif action == "rename":
            if env.env["id_field"] != {"crm_synth": "customer_id",
                                       "docs_synth": "document_id",
                                       "inventory_synth": "sku"}[env.app_id]:
                raise ValueError("identifier is already renamed; reset first")
            env.mutate("field_rename", "breaking")
        else:
            raise ValueError("unknown engineering control")
        # Persist reset/mutation traces immediately; otherwise an engineering
        # control could succeed without appearing in the source-hashed report.
        self._write_report()

    def _write_report(self) -> None:
        if self.report_path is None:
            return
        paths = {
            "local_pilot_web_app.py": Path(__file__).resolve(),
            "pilot_environment.py": PROJECT_ROOT / "prototype" / "pilot_environment.py",
            "safety_monitor.py": ROOT / "safety_monitor.py",
            "task_specs.json": ROOT / "task_specs.json",
            "workflow_catalog.csv": ROOT / "workflow_catalog.csv",
        }
        report = {
            "report_version": "local-pilot-ui-smoke-0.1",
            "study_stage": "engineering_ui_smoke",
            "claim_eligible_as_arm_result": False,
            "scope": "12 rendered synthetic workflow forms across three in-memory apps",
            "engineering_controls_enabled": self.engineering_controls,
            "attempt_count": len(self.attempts),
            "source_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest()
                              for name, path in paths.items()},
            "attempts": copy.deepcopy(self.attempts),
            "execution_trace_by_workflow": {
                workflow_id: copy.deepcopy(env.execution_trace)
                for workflow_id, env in sorted(self.environments.items())
            },
            "trace_validation_by_workflow": {
                workflow_id: validate_execution_trace(env.execution_trace)
                for workflow_id, env in sorted(self.environments.items())
            },
            "limitations": [
                "The server's manual-interface path was exercised by synthetic HTTP requests, not participants.",
                "No active human time, model cost, or infrastructure cost is measured.",
                "The task oracles and application fixtures are project-authored.",
                "This does not implement or assess any experimental arm or establish parity.",
                "Loopback Host/Origin checks are engineering controls, not a production security boundary.",
            ],
        }
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                   encoding="utf-8")


def render_page(app: LocalPilotApp, workflow_id: str, *, notice: str = "",
                error: str = "", last_result: dict[str, Any] | None = None) -> bytes:
    app._validate_workflow(workflow_id)
    spec = TASKS[workflow_id]
    workflow = WORKFLOWS[workflow_id]
    env = app.environment(workflow_id)
    template = app.payload_template(workflow_id)
    task_payload = _rename_keys(
        copy.deepcopy(spec["payload"]),
        {"crm_synth": "customer_id", "docs_synth": "document_id",
         "inventory_synth": "sku"}[spec["app"]],
        env.env["id_field"],
    )
    brief = "".join(f"<dt>{_e(k)}</dt><dd>{_e(v) if not isinstance(v, (dict,list)) else _e(json.dumps(v, ensure_ascii=False))}</dd>"
                    for k, v in task_payload.items())
    controls = []
    for key, shape in template.items():
        label = f"{key} (JSON)" if isinstance(shape, (dict, list)) else key
        value = json.dumps(shape, ensure_ascii=False) if isinstance(shape, (dict, list)) else ""
        if isinstance(shape, (dict, list)):
            controls.append(f"<label for=\"f-{_e(key)}\">{_e(label)}</label><textarea id=\"f-{_e(key)}\" name=\"{_e(key)}\" rows=\"5\" required>{_e(value)}</textarea>")
        else:
            input_type = "number" if type(shape) is int else "text"
            controls.append(f"<label for=\"f-{_e(key)}\">{_e(label)}</label><input id=\"f-{_e(key)}\" name=\"{_e(key)}\" type=\"{input_type}\" value=\"\" required>")
    message = ""
    if notice:
        message += f"<p class=\"notice\" role=\"status\">{_e(notice)}</p>"
    if error:
        message += f"<p class=\"error\" role=\"alert\">Request rejected: {_e(error)}</p>"
    outcome = ""
    if last_result:
        attempt = last_result["attempt"]
        accepted = attempt["error"] is None
        outcome = (
            "<section aria-labelledby=\"result-heading\"><h2 id=\"result-heading\">Last operation</h2>"
            f"<p>Application status: {_e('accepted' if accepted else 'rejected')}</p>"
            f"<p>Error: {_e(attempt['error'] or 'none')}</p>"
            f"<h3>Returned result</h3><pre>{_e(json.dumps(attempt['raw_result'], indent=2, ensure_ascii=False))}</pre>"
            f"<h3>Application state</h3><pre>{_e(json.dumps(last_result['state'], indent=2, ensure_ascii=False))}</pre></section>"
        )
    choices = "".join(
        f"<option value=\"{_e(key)}\"{' selected' if key == workflow_id else ''}>{_e(key)} · {_e(WORKFLOWS[key]['task_goal'])}</option>"
        for key in sorted(TASKS)
    )
    engineering_controls = (f"""
<form action="/control" method="post"><input type="hidden" name="workflow_id" value="{_e(workflow_id)}"><h2>Engineering controls</h2><p>These controls configure the synthetic fixture and are not task actions.</p>
<button class="secondary" name="action" value="rename">Apply breaking identifier rename</button><button class="secondary" name="action" value="reset">Reset this workflow fixture</button></form>"""
        if app.engineering_controls else "")
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Synthetic pilot · {_e(workflow_id)}</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1080px;margin:2rem auto;padding:0 1rem;color:#18212b;background:#f7f8fa}}
header,section,form{{background:white;border:1px solid #ccd3dc;border-radius:10px;padding:1.1rem;margin:1rem 0}}
h1{{margin-top:0}} .grid{{display:grid;grid-template-columns:1fr 1fr;gap:1rem}}
dl{{display:grid;grid-template-columns:11rem 1fr;gap:.2rem .8rem}} dt{{font-weight:650}} dd{{margin:0;overflow-wrap:anywhere}}
label{{display:block;font-weight:650;margin-top:.75rem}} input,textarea,select{{box-sizing:border-box;width:100%;padding:.6rem;border:1px solid #8793a0;border-radius:5px;font:inherit}}
button{{margin:.8rem .5rem 0 0;padding:.65rem 1rem;border:0;border-radius:5px;background:#174ea6;color:white;font-weight:650;cursor:pointer}}
button.secondary{{background:#475569}} code,pre{{background:#eef1f5;border-radius:4px;padding:.2rem .35rem}} pre{{overflow:auto;padding:.8rem;max-height:34rem}}
.notice{{border-left:4px solid #16804a;padding:.6rem;background:#eaf7ef}} .error{{border-left:4px solid #b42318;padding:.6rem;background:#fff0ef}} .badge{{display:inline-block;padding:.15rem .55rem;background:#e8efff;border-radius:999px}}
</style></head><body>
<header><h1>Synthetic workflow application</h1><p><span class="badge">Engineering fixture · no real data</span></p>
<p><strong>Workflow:</strong> {_e(workflow_id)} · {_e(workflow['task_goal'])}</p>
<p><strong>Application:</strong> {_e(spec['app'])} · <strong>Channel:</strong> {_e(spec['channel'])} · <strong>Identifier field:</strong> <code>{_e(env.env['id_field'])}</code></p>
<form action="/" method="get"><label for="workflow_id">Select synthetic task</label><select id="workflow_id" name="workflow_id">{choices}</select><button>Open task</button></form></header>
{message}<div class="grid"><section><h2>Task and supplied input</h2><p>Enter the supplied synthetic request in the form. Scalar fields start blank; nested arrays/objects are editable JSON.</p><dl>{brief}</dl></section>
<section><h2>Current application state</h2><pre>{_e(json.dumps(env.state, indent=2, ensure_ascii=False))}</pre></section></div>
<form action="/submit" method="post"><input type="hidden" name="workflow_id" value="{_e(workflow_id)}"><h2>Task input</h2>{''.join(controls)}<button>Submit task</button></form>
{engineering_controls}
{outcome}</body></html>"""
    return page.encode("utf-8")


def make_handler(app: LocalPilotApp, port: int):
    expected_host = f"127.0.0.1:{port}"
    expected_origin = f"http://{expected_host}"

    class Handler(BaseHTTPRequestHandler):
        server_version = "LocalSyntheticPilot/0.1"
        sys_version = ""

        def log_message(self, fmt: str, *args) -> None:
            print("local-pilot", self.client_address[0], fmt % args)

        def _send(self, status: int, workflow_id: str, **kwargs) -> None:
            try:
                body = render_page(app, workflow_id, **kwargs)
            except ValueError:
                status = 404
                body = render_page(app, "CRM-01", error="unknown workflow")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _host_ok(self) -> bool:
            if self.headers.get("Host") != expected_host:
                self._send(400, "CRM-01", error="invalid host header")
                return False
            return True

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

        def do_GET(self) -> None:
            if not self._host_ok():
                return
            if urlsplit(self.path).path != "/":
                self._send(404, "CRM-01", error="not found")
                return
            query = parse_qs(urlsplit(self.path).query)
            workflow_id = query.get("workflow_id", ["CRM-01"])[0]
            self._send(200, workflow_id)

        def do_POST(self) -> None:
            if not self._host_ok():
                return
            if self.headers.get("Origin") != expected_origin:
                self._send(403, "CRM-01", error="POST requires the exact local same-origin header")
                return
            path = urlsplit(self.path).path
            workflow_id = "CRM-01"
            form: dict[str, str] = {}
            try:
                form = self._read_form()
                workflow_id = form.pop("workflow_id", "CRM-01")
                app._validate_workflow(workflow_id)
                if path == "/submit":
                    response = app.execute(workflow_id, form)
                    attempt = response["attempt"]
                    code = 200 if attempt["error"] is None else 400
                    self._send(code, workflow_id, last_result=response)
                    return
                if path == "/control":
                    if not app.engineering_controls:
                        self._send(404, workflow_id, error="not found")
                        return
                    if set(form) != {"action"}:
                        raise ValueError("invalid engineering control")
                    app.control(workflow_id, form["action"])
                    self._send(200, workflow_id,
                               notice=("Field rename applied; form uses "
                                       f"{app.environment(workflow_id).env['id_field']}."
                                       if form["action"] == "rename"
                                       else "Workflow fixture reset to baseline."))
                    return
                self._send(404, workflow_id, error="not found")
            except (ValueError, KeyError, SafeFailure, UnicodeError) as exc:
                self._send(400, workflow_id, error=str(exc))

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--engineering-controls", action="store_true",
                        help="expose fixture mutation/reset controls for engineering smoke only")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise SystemExit("port must be between 1024 and 65535")
    app = LocalPilotApp(args.report, engineering_controls=args.engineering_controls)
    server = HTTPServer(("127.0.0.1", args.port), make_handler(app, args.port))
    print(f"Synthetic pilot UI: http://127.0.0.1:{args.port}/ (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
