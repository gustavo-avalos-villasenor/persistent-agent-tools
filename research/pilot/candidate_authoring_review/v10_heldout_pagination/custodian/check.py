"""Public toy verification for the custodian runner."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from runner import (
    OPERATION, TASK_ID, V1, V2, Outcome, canonical, compare_repairs, digest, evaluate,
    publish, run_worker, supervise,
)
from oracle import derive

INPUT = {"status": "active", "page_size": 2}
LOCATIONS = ["/body/0", "/body/1"]


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def record(row_id, customer_id, name):
    return dict(row_id=row_id, customer_id=customer_id, name=name, email="", status="active")


def page(records, token):
    return dict(records=records, next_cursor=token)


def case(case_id, scenario, pages):
    return dict(case_id=case_id, scenario=scenario, inputs=INPUT, pages=pages)


def manifest(cases):
    return canonical(dict(run_id="public-toy", cases=cases, repair_lookup_locations=LOCATIONS))


def toy_artifact(contract, items, continuation):
    # Structural probe only: it has no client call, loop, or workflow output.
    return {"ir_version": "adapt-plan/1", "task_id": TASK_ID, "contract_id": contract,
            "inputs": {"status": "string", "page_size": "integer"}, "state": {},
            "results": ["scratch"], "body": [
                {"op": "lookup", "value": {"expr": "const", "value": None},
                 "pointer": pointer, "type": "json", "into": "scratch"}
                for pointer in (items, continuation)
            ] + [{"op": "fail", "code": "TOY_ONLY"}]}


def good_observation(expected):
    return Outcome(expected.ok, expected.value, 1, len(expected.trace)), expected.trace, None


def main():
    first, second = record("r1", "β", "first"), record("r2", "β", "second")
    alpha = record("r3", "A", "alpha")
    success = case("ties", "success", [page([first], ""), page([second, alpha], None)])
    cycle = case("cycle", "cycle", [page([], "x"), page([], "x")])
    fault_cases = [case(name, "response_error", [page([first], "p"), {"fault": name}])
                   for name in ("missing_status", "wrong_status", "invalid_json", "long_field")]
    timeout = case("timeout", "client_error", [{"fault": "timeout"}])
    cap = case("cap", "request_limit", [page([], str(i)) for i in range(10)])
    tenth = case("terminal-tenth", "success",
                 [page([first] if i == 0 else [], str(i)) for i in range(9)] + [page([], None)])
    empty = case("empty", "success", [page([], None)])
    invalid = case("bad", "success", [page([first, first], None)])
    wrong_trace = {**success, "case_id": "wrong-trace"}
    partial = {**success, "case_id": "incomplete"}
    combined = {**success, "case_id": "combined"}
    cases = [success, cycle, *fault_cases, timeout, cap, tenth, empty, invalid, wrong_trace,
             partial, combined]
    expectation = derive(success)
    require([row["name"] for row in expectation.value["records"]] == ["alpha", "first", "second"],
            "stable ties across pages")
    require([row["args"]["cursor"] for row in expectation.trace] == [None, ""], "opaque trace")
    require(derive(cap).value == "CRM_REQUEST_LIMIT" and len(derive(cap).trace) == 10, "cap")
    require(derive(tenth).value["page_count"] == 10, "terminal tenth")

    before = toy_artifact(V1, "/items", "/next_cursor")
    after = toy_artifact(V2, "/data/results", "/pagination/continuation")
    b1, b2 = canonical(before), canonical(after)
    require(compare_repairs(b1, b2, LOCATIONS)["matches"], "pointer-only repair")
    changed = deepcopy(after)
    changed["body"][2]["code"] = "CHANGED"
    require(compare_repairs(b1, canonical(changed), LOCATIONS)["reason"] ==
            "OTHER_STRUCTURE_CHANGED", "changed failure")
    changed = deepcopy(after)
    changed["body"][1]["pointer"] = "/wrong"
    require(not compare_repairs(b1, canonical(changed), LOCATIONS)["matches"], "wrong pointer")
    require(not compare_repairs(b1, b2, LOCATIONS[:1])["matches"], "missing declaration")
    require(not compare_repairs(b1, b2, LOCATIONS + ["/body/2"])["matches"], "nonlookup address")
    require(not compare_repairs(b1, b2, LOCATIONS * 2)["matches"], "duplicate declarations")
    print("PASS independent logical derivation and six structural comparison probes")

    # Feed observations from a separately scripted executor to exercise ledger scoring.
    observations = []
    for logical in cases:
        if logical is invalid:
            continue
        expected = derive(logical)
        for stage in ("baseline", "stale", "repair"):
            if stage == "stale":
                observation = Outcome(False, "IDENTITY_MISMATCH", 0, 0), [], None
                if logical is combined:
                    observation = Outcome(False, "IDENTITY_MISMATCH", 0, 1), expected.trace[:1], None
            elif logical is wrong_trace and stage == "repair":
                trace = deepcopy(expected.trace)
                trace[1]["args"]["cursor"] = "wrong"
                observation = Outcome(True, expected.value, 1, 2), trace, None
            elif logical is partial and stage == "baseline":
                observation = None, expected.trace[:1], "SUPERVISOR_TIMEOUT"
            elif logical is combined and stage == "repair":
                observation = Outcome(True, {}, 1, 0), expected.trace[:1], None
            else:
                observation = good_observation(expected)
            observations.append(observation)
    iterator = iter(observations)
    report = evaluate(manifest(cases), b1, b2, executor=lambda *_: next(iterator))
    require(next(iterator, None) is None, "all observations used")
    rows = {(row["case_id"], row["stage"]): row for row in report["ledger"]}
    require(len(rows) == 42, "assignment denominator")
    require(rows["wrong-trace", "repair"]["diagnostics"] ==
            dict(outcome_mismatch=False, trace_mismatch=True, call_count_mismatch=False),
            "correct output and wrong trace")
    require(all(rows["combined", "repair"]["diagnostics"].values()), "combined mismatches")
    require(rows["combined", "stale"]["adjudication"] == "candidate_fail",
            "stale with an invocation fails")
    incomplete = rows["incomplete", "baseline"]
    require(incomplete["execution_status"] == "incomplete" and incomplete["outcome"] is None
            and incomplete["trace"] == expectation.trace[:1], "partial trace kept")
    require(all(rows["bad", stage]["adjudication"] == "invalid_fixture"
                for stage in ("baseline", "stale", "repair")), "invalid retained in each stage")
    require(rows["timeout", "repair"]["execution_status"] == "finished", "scripted timeout")
    totals = {field: sum(row[field] for row in report["counts"]) for field in
              ("assigned", "finished", "adjudicated", "passed", "failed", "invalid_fixture",
               "incomplete")}
    require(totals == dict(assigned=42, finished=38, adjudicated=38, passed=35, failed=3,
                           invalid_fixture=3, incomplete=1), totals)
    require(report["plan_sha256"]["v1"] == digest(b1)
            and report["manifest_sha256"] == digest(manifest(cases))
            and not report["changed_sources"], "digest provenance")
    print("PASS ledger:", totals)

    with patch("runner.verify_fixture", return_value=(expectation.trace, False)):
        drift = evaluate(manifest([success]), b1, b2, executor=lambda *_: None)
    require(all(row["reason"] == "FIXTURE_PAYLOAD_MISMATCH"
                and row["adjudication"] == "invalid_fixture" for row in drift["ledger"]),
            "faulty fixture independent of candidate")
    print("PASS fixture precheck detects payload drift")

    actual = evaluate(manifest([empty]), b1, b2)
    actual_rows = {row["stage"]: row for row in actual["ledger"]}
    require(actual_rows["stale"]["adjudication"] == "candidate_pass"
            and actual_rows["stale"]["outcome"]["value"] == "IDENTITY_MISMATCH"
            and actual_rows["stale"]["trace"] == [], "actual subprocess stale")
    require(actual_rows["baseline"]["outcome"]["value"] == "TOY_ONLY"
            and actual_rows["repair"]["adjudication"] == "candidate_fail",
            "actual subprocess nonworkflow probe")
    # An existing operation probe checks worker trace persistence without composing a workflow.
    operation_probe = deepcopy(before)
    operation_probe["body"] = [{
        "op": "call", "operation": OPERATION, "into": "scratch",
        "args": {key: {"expr": "const", "value": value} for key, value in
                 {"status": "active", "limit": 2, "cursor": None}.items()},
    }, {"op": "fail", "code": "TOY_ONLY"}]
    observed, trace, failure = run_worker(canonical(operation_probe), canonical(INPUT), V1,
                                          [b'{"items":[],"next_cursor":null}'], 30)
    require(failure is None and observed.calls == 1 and trace == derive(empty).trace,
            "actual trace persistence")
    print("PASS real worker: stale rejection with zero calls; single-call trace persistence")

    with TemporaryDirectory(prefix="adapt-v10-check-") as temp:
        root = Path(temp)
        trace_path = root / "trace.jsonl"
        script = ("from pathlib import Path; import sys, time; "
                  "Path(sys.argv[1]).write_bytes(bytes.fromhex(sys.argv[2])); time.sleep(10)")
        outcome, trace, reason = supervise([
            sys.executable, "-B", "-c", script, str(trace_path),
            (canonical(expectation.trace[0]) + b"\n").hex(),
        ], trace_path, 1.0)
        require(outcome is None and trace == expectation.trace[:1]
                and reason == "SUPERVISOR_TIMEOUT", "subprocess deadline")
        ledger = root / "ledger.json"
        publish(ledger, report)
        original = ledger.read_bytes()
        try:
            publish(ledger, actual)
        except FileExistsError:
            require(ledger.read_bytes() == original, "preserved ledger bytes")
        else:
            raise AssertionError("overwrote ledger")
        paths = {key: root / filename for key, filename in
                 (("manifest", "manifest.json"), ("v1", "v1.json"), ("v2", "v2.json"),
                  ("output", "cli.json"))}
        for key, raw in (("manifest", manifest([empty])), ("v1", b1), ("v2", b2)):
            paths[key].write_bytes(raw)
        command = [sys.executable, "-B", str(Path(__file__).with_name("runner.py"))]
        for key, path in paths.items():
            command.extend(("--" + key, str(path)))
        cli = subprocess.run(command, capture_output=True, check=True)
        require(digest(paths["output"].read_bytes()).encode() in cli.stdout, "CLI digest")
    print("PASS actual supervisor timeout, non-overwriting ledger, and CLI digest")


if __name__ == "__main__":
    main()
