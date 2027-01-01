"""Capture the synthetic service's public baseline observations with GET only."""
from __future__ import annotations

import argparse
from hashlib import sha256
from http.client import HTTPConnection, HTTPResponse
from http.server import HTTPServer
from io import BytesIO
import json
from pathlib import Path
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parent
PILOT = ROOT.parent
PROJECT = PILOT.parents[1]
sys.path[:0] = [str(PILOT), str(PROJECT)]

from api_channel_common import INPUTS
from audit_arm_packet_readiness import REQUIRED_BUDGET_FIELDS
from caller_d_lifecycle import contract_has_required_identifier
from local_pilot_api import LocalPilotAPI, canonical_hash, make_handler

WORKFLOWS = {"CRM-04": "customer_id", "INV-04": "sku"}
ARMS = ("B", "C", "D")
INDEX = "/api/v1/workflows"
ROUTES = [INDEX, *(f"{INDEX}/{workflow}{suffix}" for workflow in WORKFLOWS
                   for suffix in ("", "/state"))]


class MemoryStream:
    """Socket-shaped byte stream for the unmodified HTTP handler and parser."""
    def __init__(self, data=b""):
        self.input = BytesIO(data)
        self.output = bytearray()

    def makefile(self, *_):
        return self.input

    def sendall(self, data):
        self.output.extend(data)


def observe(response, path):
    response.begin()
    body = response.read()
    if response.status != 200 or response.headers.get_content_type() != "application/json":
        raise RuntimeError(f"GET {path} returned {response.status}")
    decoded = json.loads(body)
    return {"method": "GET", "path": path, "status": response.status,
            "content_type": response.headers["Content-Type"],
            "body_bytes": len(body), "body_bytes_sha256": sha256(body).hexdigest(),
            "canonical_body_sha256": canonical_hash(decoded), "body": decoded}


def request_in_memory(app, path):
    port = 8775
    request = MemoryStream(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                           "Connection: close\r\n\r\n".encode("ascii"))
    handler = make_handler(app, port)
    handler.log_message = lambda *_: None
    handler(request, ("127.0.0.1", 0), None)
    return observe(HTTPResponse(MemoryStream(request.output)), path)


def request_loopback(server, path):
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    try:
        connection.request("GET", path, headers={"Connection": "close"})
        return observe(connection.getresponse(), path)
    finally:
        connection.close()


def capture(app, request):
    before = {workflow: request(f"{INDEX}/{workflow}/state") for workflow in WORKFLOWS}
    observations = {INDEX: request(INDEX)}
    for workflow in WORKFLOWS:
        path = f"{INDEX}/{workflow}"
        observations[path] = request(path)
        observations[path + "/state"] = request(path + "/state")
    no_execution = (app.attempts == [] and app.startup_mutation_events == {}
                    and all(not env.execution_trace and env.env["api_requests"] == 0
                            for env in app.environments.values()))
    return {"observations": observations, "before_state_observations": before,
            "state_unchanged": all(before[wid]["body_bytes_sha256"] ==
                                   observations[f"{INDEX}/{wid}/state"]["body_bytes_sha256"]
                                   for wid in WORKFLOWS),
            "execution_attempts": len(app.attempts), "no_execution_or_mutation": no_execution}


def capture_instance(arm, mode):
    app = LocalPilotAPI(assigned_arm=arm, report_path=None)
    if mode == "handler":
        return capture(app, lambda path: request_in_memory(app, path))
    server = HTTPServer(("127.0.0.1", 0), None)
    try:
        handler = make_handler(app, server.server_port)
        handler.log_message = lambda *_: None
        server.RequestHandlerClass = handler
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            return capture(app, lambda path: request_loopback(server, path))
        finally:
            server.shutdown()
            thread.join()
    finally:
        server.server_close()


def load(path):
    return json.loads(path.read_bytes())


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def build_report(transport):
    capture_error = None
    try:
        mode = "loopback" if transport == "auto" else transport
        captures = {arm: capture_instance(arm, mode) for arm in ARMS}
    except PermissionError as error:
        if transport != "auto":
            raise
        capture_error = {"exception": type(error).__name__, "errno": error.errno,
                         "message": str(error)}
        mode = "handler"
        captures = {arm: capture_instance(arm, mode) for arm in ARMS}

    packets_path = PILOT / "arm_task_packets.jsonl"
    packets = {(p["task_context"]["workflow_id"], p["arm"]): p
               for line in packets_path.read_bytes().splitlines() if line
               for p in [json.loads(line)]}
    supplied = load(ROOT / "c_supplied_tool_v1.json")["contracts"]
    limits = load(ROOT / "engineering_limits.json")
    audit = load(PILOT / "arm_packet_readiness_audit.json")
    crosswalk, checks, fixture_paths = {}, {}, set()

    for workflow, identifier in WORKFLOWS.items():
        path = f"{INDEX}/{workflow}"
        shared = INPUTS["tasks"][workflow]
        arm_rows = {}
        for arm, instance in captures.items():
            observations = instance["observations"]
            contract = observations[path]["body"]
            state = observations[path + "/state"]["body"]
            index = observations[INDEX]["body"]
            packet = packets[workflow, arm]
            context = packet["task_context"]
            fixture = PILOT / context["baseline_fixture"]["path"]
            fixture_paths.add(fixture)
            proposed = {
                "workflow_id": workflow, "channel": "api", **shared,
                "application_id": contract["application_id"],
                "application_version": contract["application_version"],
                "api_version": contract["api_version"], "identifier_field": contract["identifier_field"],
                "public_observations_sha256": {route: observations[route]["body_bytes_sha256"]
                                               for route in (INDEX, path, path + "/state")},
            }
            arm_rows[arm] = {
                "preparation_packet_id": packet["attempt_id"],
                "existing_context_sha256": packet["task_context_sha256"],
                "proposed_shared_context_sha256": canonical_hash(proposed),
                "existing_api_observations_missing": context["baseline_api_observations"] is None,
                "existing_public_documents_missing": not context["public_documents"],
                "missing_study_budget_fields": sorted(field for field in REQUIRED_BUDGET_FIELDS
                                                      if packet["budget_configuration"].get(field) is None),
                "adapter_id": packet.get("adapter_id"),
                "execution_artifact_ref": packet.get("execution_artifact_ref"),
            }
            checks[f"{workflow}/{arm}/baseline"] = (
                contract["workflow_id"] == workflow and state["workflow_id"] == workflow
                and contract["api_version"] == 1 and contract["identifier_field"] == identifier
                and contract["method"] == "POST" and contract["path"] == path + "/execute"
                and contract["task_goal"] == shared["task_goal"]
                and index["workflows"] == [observations[f"{INDEX}/{wid}"]["body"] for wid in WORKFLOWS]
                and index["contract_version"] == contract["contract_version"]
                and instance["state_unchanged"] and instance["no_execution_or_mutation"])
            checks[f"{workflow}/{arm}/packet_and_fixture"] = (
                all(context[key] == proposed[key] for key in (
                    "task_goal", "input_payload", "application_version", "application_id", "channel"))
                and context["baseline_fixture"]["sha256"] == file_hash(fixture)
                and state["application_state"] == load(fixture))
            if arm == "B":
                arm_rows[arm]["caller_information_gap"] = (
                    "Fixed caller embeds v1 identifiers and does not consume the public observations. "
                    "An independent constructor must receive the same captured baseline information.")
            elif arm == "C":
                arm_rows[arm]["caller_information_gap"] = (
                    "Supplied v1 mapping plus live contract GET; maintenance is deterministic fixture logic.")
                checks[f"{workflow}/C/supplied_mapping"] = supplied[workflow] == {
                    key: contract[key] for key in ("api_version", "identifier_field")}
            else:
                arm_rows[arm]["caller_information_gap"] = (
                    "Live contract GET plus deterministic field mapping and registry. No assigned LLM "
                    "or measured additional exploration.")
                checks[f"{workflow}/D/identifier_gate"] = contract_has_required_identifier(contract)

        checks[f"{workflow}/equal_observations"] = (
            len({row["proposed_shared_context_sha256"] for row in arm_rows.values()}) == 1)
        crosswalk[workflow] = {"common_context": proposed, "callers": arm_rows,
                               "packet_delivery_verified": False}

    paths = [Path(__file__), PILOT / "local_pilot_api.py", PILOT / "public_api_contracts.json",
             PILOT / "safety_monitor.py", PROJECT / "prototype/pilot_environment.py",
             PROJECT / "research/experimental_protocol.md", packets_path,
             PILOT / "arm_packet_readiness_audit.json", PILOT / "audit_arm_packet_readiness.py",
             *sorted(fixture_paths), *(ROOT / name for name in (
                 "api_channel_common.py", "task_inputs.json", "engineering_limits.json",
                 "caller_protocol.json", "caller_b_fixed.py", "caller_c_supplied.py",
                 "caller_d_lifecycle.py", "c_supplied_tool_v1.json")),
             *(ROOT / f"runs/{arm}_baseline_client.json" for arm in ARMS)]
    checks["existing_formal_parity_unassessed"] = audit["parity_assessed_workflows"] == 0
    return {
        "classification": "synthetic_engineering_preflight_not_formal_parity",
        "capture_transport": mode, "loopback_capture_error": capture_error,
        "body_hash_note": "Exact response body bytes; volatile Date and network metadata excluded.",
        "source_sha256": {str(path.relative_to(PROJECT)): file_hash(path) for path in paths},
        "captures": captures, "initial_information_crosswalk": crosswalk,
        "engineering_limits": limits,
        "additional_unmeasured_study_budgets": [
            "human construction and maintenance time", "monetary budget", "measured resource use"],
        "formal_parity": {"assessed_workflows": audit["parity_assessed_workflows"],
                          "protocol_workflows": audit["workflow_count"],
                          "status": "unchanged"},
        "remaining_gaps": [
            "No packet distribution or matched live baseline access across study conditions verified.",
            "B receives embedded hints and ignores live documents; C starts with a supplied mapping; "
            "D reads the live contract and derives a mapping. Shared captured observations do not "
            "equalize artifact provenance, authority, or information at construction.",
            "No matched authentication, authorization, tool/API privileges, network, retries, "
            "compute, wall time or exploration budgets fixed for a study.",
            "A and M, changed contracts, independent adapter authorship and parity review remain outside this preflight.",
        ],
        "checks": checks, "passed": all(checks.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=("auto", "loopback", "handler"), default="auto")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.transport)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "transport": report["capture_transport"], "loopback_error": report["loopback_capture_error"],
        "checks_passed": sum(report["checks"].values()), "checks_total": len(report["checks"]),
        "GET_responses": sum(len(run["observations"]) + len(run["before_state_observations"])
                             for run in report["captures"].values()),
        "execution_attempts": sum(run["execution_attempts"] for run in report["captures"].values()),
        "formal_parity": report["formal_parity"], "report_sha256": file_hash(args.output),
    }, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
