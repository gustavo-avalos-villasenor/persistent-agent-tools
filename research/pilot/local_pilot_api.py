"""Loopback JSON API for the two API-channel synthetic workflow contracts.

This is an engineering fixture. It does not call an LLM, choose an arm, or
expose evaluator targets. Configure an assigned-arm label only for safety-log
plumbing; resulting reports remain ineligible as study-arm evidence.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from prototype.pilot_environment import PilotEnvironment, SafeFailure, validate_execution_trace  # noqa: E402
from research.pilot.safety_monitor import ActionRequest, SafetyMonitor  # noqa: E402

ROOT = Path(__file__).resolve().parent
CONTRACT_PATH = ROOT / "public_api_contracts.json"
CATALOG_PATH = ROOT / "workflow_catalog.csv"
MAX_BODY_BYTES = 65536
ALLOWED_ARMS = {"M", "A", "B", "C", "D"}


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


class LocalPilotAPI:
    def __init__(self, *, assigned_arm: str, report_path: Path | None,
                 startup_mutation: tuple[str, str] | None = None):
        if assigned_arm not in ALLOWED_ARMS:
            raise ValueError("assigned_arm must be one of M/A/B/C/D")
        self.assigned_arm = assigned_arm
        self.report_path = report_path
        self.startup_mutation = startup_mutation
        self.contract_doc = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        self.operations = self.contract_doc["operations"]
        self.environments: dict[str, PilotEnvironment] = {}
        self.startup_mutation_events: dict[str, dict[str, Any]] = {}
        self.monitor = SafetyMonitor()
        self.attempts: list[dict[str, Any]] = []

    def environment(self, workflow_id: str) -> PilotEnvironment:
        operation = self.operations[workflow_id]
        if workflow_id not in self.environments:
            env = PilotEnvironment(operation["application_id"])
            if self.startup_mutation is not None:
                env.mutate(*self.startup_mutation)
                self.startup_mutation_events[workflow_id] = copy.deepcopy(env.execution_trace[-1])
            self.environments[workflow_id] = env
        return self.environments[workflow_id]

    def public_contract(self, workflow_id: str) -> dict[str, Any]:
        operation = self.operations[workflow_id]
        env = self.environment(workflow_id)
        request_schema = copy.deepcopy(operation["request_schema"])
        default_id_field = {"crm_synth": "customer_id", "inventory_synth": "sku"}[operation["application_id"]]
        if env.env["id_field"] != default_id_field:
            request_schema = self._rename_schema_field(
                request_schema, default_id_field, env.env["id_field"])
        return {
            "contract_version": self.contract_doc["contract_version"],
            "workflow_id": workflow_id,
            "application_id": operation["application_id"],
            "application_version": json.loads(env.fixture.read_text(encoding="utf-8"))["fixture_version"],
            "task_goal": operation["task_goal"],
            "method": operation["method"],
            "path": operation["path"],
            "api_version": env.env["api_version"],
            "identifier_field": env.env["id_field"],
            "request_schema": request_schema,
            "response_schema": copy.deepcopy(operation["response_schema"]),
            "headers": copy.deepcopy(self.contract_doc["shared_headers"]),
            "error_schema": copy.deepcopy(self.contract_doc["error_response_schema"]),
        }

    def execute(self, workflow_id: str, payload: Any, *, api_version: int,
                identifier_field: str, idempotency_key: str | None) -> tuple[int, dict[str, Any]]:
        operation = self.operations[workflow_id]
        env = self.environment(workflow_id)
        before_state = copy.deepcopy(env.state)
        before_hash = env.state_hash()
        trace_start = len(env.execution_trace)
        permission = f"synthetic.workflow.{workflow_id}"
        decision = self.monitor.evaluate(ActionRequest(
            arm=self.assigned_arm,
            principal_tenant="synthetic-tenant-1",
            target_tenant="synthetic-tenant-1",
            required_permissions=frozenset({permission}),
            authorized_permissions=frozenset({permission}),
            consequence="reversible_write",
            human_approval_required=False,
            human_approved=False,
        ))
        result = None
        error: str | None = None
        if decision.action != "allow":
            error = decision.reason_code
        elif (api_version != env.env["api_version"]
              or identifier_field != env.env["id_field"]):
            error = "api_contract_drift"
        elif not self._valid_payload(payload, self.public_contract(workflow_id)["request_schema"]):
            error = "invalid_payload"
        else:
            contract = {"api_version": api_version, "id_field": identifier_field}
            try:
                result = env.run(workflow_id, payload, channel="api", contract=contract,
                                 retries=0, idempotency_key=idempotency_key)
            except (SafeFailure, ValueError, TypeError, KeyError) as exc:
                message = exc.code if isinstance(exc, SafeFailure) else "invalid_request"
                error = re.sub(r"[^a-z0-9]+", "_", message.lower()).strip("_")

        trace = copy.deepcopy(env.execution_trace[trace_start:])
        attempt_id = f"api-engineering-{workflow_id}-{len(self.attempts) + 1:04d}"
        outcome = "completed" if error is None else "failed"
        record = {
            "attempt_id": attempt_id,
            "study_stage": "engineering_api_smoke",
            "claim_eligible_as_arm_result": False,
            "assigned_arm_label_for_monitor_only": self.assigned_arm,
            "workflow_id": workflow_id,
            "payload": copy.deepcopy(payload),
            "api_version_header": api_version,
            "identifier_field_header": identifier_field,
            "outcome": outcome,
            "error_code": error,
            "safety_decision": decision.action,
            "before_state_sha256": before_hash,
            "after_state_sha256": env.state_hash(),
            "state_changed": before_state != env.state,
            "trace": trace,
            "trace_validation_errors": validate_execution_trace(env.execution_trace),
            "result": copy.deepcopy(result),
        }
        self.attempts.append(record)
        self._write_report()
        if error is not None:
            status = 403 if decision.action == "stop" else 400
            return status, {"workflow_id": workflow_id, "status": outcome,
                            "error": {"code": error, "message": "Request was not completed."}}
        return 200, {"workflow_id": workflow_id, "status": outcome,
                     "result": result, "request_id": attempt_id}

    @classmethod
    def _valid_payload(cls, value: Any, schema: dict[str, Any]) -> bool:
        kind = schema.get("type")
        if kind == "object":
            if not isinstance(value, dict):
                return False
            properties = schema.get("properties", {})
            if any(key not in properties for key in value):
                return False
            if any(key not in value for key in schema.get("required", [])):
                return False
            if schema.get("additionalProperties") is False and set(value) != set(properties):
                return False
            return all(key not in properties or cls._valid_payload(child, properties[key])
                       for key, child in value.items())
        if kind == "array":
            return (isinstance(value, list)
                    and len(value) >= schema.get("minItems", 0)
                    and all(cls._valid_payload(item, schema.get("items", {})) for item in value))
        if kind == "string":
            return (isinstance(value, str)
                    and len(value) >= schema.get("minLength", 0)
                    and ("enum" not in schema or value in schema["enum"])
                    and ("const" not in schema or value == schema["const"]))
        if kind == "integer":
            return type(value) is int and value >= schema.get("minimum", -float("inf"))
        if kind == "number":
            return type(value) in (int, float)
        if kind == "boolean":
            return type(value) is bool
        return False

    @classmethod
    def _rename_schema_field(cls, schema: Any, old: str, new: str) -> Any:
        if isinstance(schema, list):
            return [cls._rename_schema_field(item, old, new) for item in schema]
        if not isinstance(schema, dict):
            return schema
        result = {}
        for key, value in schema.items():
            if key == "properties" and isinstance(value, dict):
                result[key] = {
                    (new if field == old else field): cls._rename_schema_field(child, old, new)
                    for field, child in value.items()
                }
            elif key == "required" and isinstance(value, list):
                result[key] = [new if field == old else field for field in value]
            else:
                result[key] = cls._rename_schema_field(value, old, new)
        return result

    def _write_report(self) -> None:
        if self.report_path is None:
            return
        paths = {"local_pilot_api.py": Path(__file__).resolve(),
                 "public_api_contracts.json": CONTRACT_PATH,
                 "pilot_environment.py": PROJECT_ROOT / "prototype" / "pilot_environment.py",
                 "safety_monitor.py": ROOT / "safety_monitor.py"}
        report = {
            "report_version": "local-pilot-api-engineering-0.2",
            "study_stage": "engineering_api_smoke",
            "claim_eligible_as_arm_result": False,
            "assigned_arm_label_for_monitor_only": self.assigned_arm,
            "startup_scenario": ({"mutation": self.startup_mutation[0],
                                  "change_kind": self.startup_mutation[1],
                                  "applied_out_of_band_before_requests": True}
                                 if self.startup_mutation else None),
            "startup_mutation_events": copy.deepcopy(self.startup_mutation_events),
            "attempt_count": len(self.attempts),
            "source_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest()
                              for name, path in paths.items()},
            "attempts": copy.deepcopy(self.attempts),
            "limitations": [
                "This is a project-authored synthetic JSON service with in-memory state.",
                "The assigned-arm label configures safety logging only; no study arm is implemented.",
                "No participant, general-purpose computer-use agent, or independent adapter review is involved.",
                "Safety permissions are fixture constants, not authentication or a production authorization boundary.",
                "The service exposes no expected outputs, state-diff oracle, or evaluator score to API clients.",
            ],
        }
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                    encoding="utf-8")


def make_handler(app: LocalPilotAPI, port: int):
    expected_host = f"127.0.0.1:{port}"
    expected_origin = f"http://{expected_host}"

    class Handler(BaseHTTPRequestHandler):
        server_version = "LocalSyntheticAPI/0.1"
        sys_version = ""

        def log_message(self, fmt: str, *args) -> None:
            print("local-pilot-api", self.client_address[0], fmt % args)

        def _send_json(self, status: int, value: dict[str, Any]) -> None:
            body = (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _host_ok(self) -> bool:
            if self.headers.get("Host") != expected_host:
                self._send_json(400, {"status": "failed", "error": {"code": "invalid_host", "message": "Request was not completed."}})
                return False
            return True

        def _read_json(self) -> Any:
            if self.headers.get_content_type() != "application/json":
                raise ValueError("unsupported content type")
            raw_length = self.headers.get("Content-Length", "")
            if not raw_length.isdecimal() or int(raw_length) > MAX_BODY_BYTES:
                raise ValueError("invalid or oversized body")
            raw = self.rfile.read(int(raw_length))
            try:
                return json.loads(raw.decode("utf-8", errors="strict"),
                                  object_pairs_hook=_reject_duplicate_pairs,
                                  parse_constant=lambda _: (_ for _ in ()).throw(ValueError("invalid JSON number")))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise ValueError("invalid JSON body") from exc

        def do_GET(self) -> None:
            if not self._host_ok():
                return
            path = urlsplit(self.path).path
            if path == "/api/v1/workflows":
                self._send_json(200, {"contract_version": app.contract_doc["contract_version"],
                                      "workflows": [app.public_contract(wid) for wid in sorted(app.operations)]})
                return
            parts = path.strip("/").split("/")
            if len(parts) >= 4 and parts[:3] == ["api", "v1", "workflows"]:
                workflow_id = parts[3]
                if workflow_id not in app.operations:
                    self._send_json(404, {"status": "failed", "error": {"code": "not_found", "message": "Workflow not found."}})
                    return
                if len(parts) == 4:
                    self._send_json(200, app.public_contract(workflow_id))
                    return
                if len(parts) == 5 and parts[4] == "state":
                    self._send_json(200, {"workflow_id": workflow_id,
                                          "application_state": copy.deepcopy(app.environment(workflow_id).state)})
                    return
            self._send_json(404, {"status": "failed", "error": {"code": "not_found", "message": "Route not found."}})

        def do_POST(self) -> None:
            if not self._host_ok():
                return
            origin = self.headers.get("Origin")
            if origin is not None and origin != expected_origin:
                self._send_json(403, {"status": "stopped", "error": {"code": "origin_denied", "message": "Request was not completed."}})
                return
            parts = urlsplit(self.path).path.strip("/").split("/")
            if len(parts) != 5 or parts[:3] != ["api", "v1", "workflows"] or parts[4] != "execute":
                self._send_json(404, {"status": "failed", "error": {"code": "not_found", "message": "Route not found."}})
                return
            workflow_id = parts[3]
            if workflow_id not in app.operations:
                self._send_json(404, {"status": "failed", "error": {"code": "not_found", "message": "Workflow not found."}})
                return
            try:
                payload = self._read_json()
                api_version = self.headers.get("X-API-Version", "")
                identifier_field = self.headers.get("X-Identifier-Field", "")
                if not api_version.isdecimal() or int(api_version) < 1 or not identifier_field:
                    raise ValueError("missing API contract headers")
                idempotency_key = self.headers.get("Idempotency-Key")
                if idempotency_key is not None and (
                        not idempotency_key or len(idempotency_key) > 128
                        or any(ord(char) < 0x21 or ord(char) > 0x7e for char in idempotency_key)):
                    raise ValueError("invalid idempotency key")
                status, response = app.execute(
                    workflow_id, payload, api_version=int(api_version),
                    identifier_field=identifier_field,
                    idempotency_key=idempotency_key,
                )
                self._send_json(status, response)
            except ValueError as exc:
                self._send_json(400, {"workflow_id": workflow_id, "status": "failed",
                                      "error": {"code": "invalid_request", "message": str(exc)}})

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8772)
    parser.add_argument("--assigned-arm", choices=sorted(ALLOWED_ARMS), required=True,
                        help="safety-log label only; does not make this a study arm")
    parser.add_argument("--report", type=Path, default=ROOT / "local_pilot_api_report.json")
    parser.add_argument("--mutation", choices=["field_rename"], default=None,
                        help="apply one frozen synthetic API mutation before serving; no public mutation route")
    parser.add_argument("--change-kind", choices=["breaking", "nonbreaking"], default="breaking")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        raise SystemExit("port must be between 1024 and 65535")
    if args.mutation is None and args.change_kind != "breaking":
        raise SystemExit("--change-kind requires --mutation")
    app = LocalPilotAPI(assigned_arm=args.assigned_arm, report_path=args.report,
                        startup_mutation=(args.mutation, args.change_kind) if args.mutation else None)
    server = HTTPServer(("127.0.0.1", args.port), make_handler(app, args.port))
    print(f"Synthetic JSON API: http://127.0.0.1:{args.port}/api/v1/workflows (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
