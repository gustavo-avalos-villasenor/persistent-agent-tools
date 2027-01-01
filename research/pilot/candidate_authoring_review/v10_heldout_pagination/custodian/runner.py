"""Synthetic v10 custodian runner. See README.md for the artifact formats."""
import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
PACKET = ROOT.parent
sys.path[:0] = [str(ROOT), str(PACKET), str(PACKET / "runtime"), str(PACKET / "public_client")]

from interpreter import Fault, Outcome, decode_json, execute, MAX_CALLS, MAX_STEPS
from client import InMemoryClient, OPERATION, TASK_ID, V1, V2, capability_policy
from oracle import Expectation, InvalidFixture, derive
from score_case import score_finished_case

STAGES = {"baseline": (V1, "v1"), "stale": (V2, "v1"), "repair": (V2, "v2")}
POINTER_CHANGES = {"/items": "/data/results", "/next_cursor": "/pagination/continuation"}
DEFAULT_TIMEOUT = 30.0
POLICY = {"operations": capability_policy(), "task_id": TASK_ID,
          "call_limit": MAX_CALLS, "step_limit": MAX_STEPS}


def canonical(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("ascii")


def digest(raw):
    return sha256(raw).hexdigest()


def read_json(raw):
    def pairs(entries):
        value = {}
        for key, item in entries:
            if key in value:
                raise ValueError("duplicate JSON key")
            value[key] = item
        return value

    def reject(_):
        raise ValueError("non-integral JSON number")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_float=reject, parse_constant=reject)


def envelope(records, cursor, contract):
    if contract == V1:
        return {"items": records, "next_cursor": cursor}
    return {"data": {"results": records}, "pagination": {"continuation": cursor}}


def script_for(case, contract):
    """Materialize wire replies separately from the oracle."""
    replies = []
    for page in case["pages"]:
        if "records" in page:
            rows = [{k: v for k, v in record.items() if k != "row_id"}
                    for record in page["records"]]
            replies.append(canonical(envelope(rows, page["next_cursor"], contract)))
            continue
        fault = page["fault"]
        if fault == "invalid_json":
            replies.append(b'{"truncated":')
        elif fault in ("timeout", "transport_error", "http_error"):
            replies.append({"timeout": "CLIENT_TIMEOUT", "transport_error": "TRANSPORT_ERROR",
                            "http_error": "HTTP_ERROR"}[fault])
        else:
            status = case["inputs"]["status"]
            row = {"customer_id": "bad", "name": "", "email": "", "status": status}
            if fault == "missing_status":
                del row["status"]
            elif fault == "wrong_status":
                row["status"] = "inactive" if status == "active" else "active"
            elif fault == "long_field":
                row["name"] = "x" * 65
            else:
                raise ValueError("unknown materializer fault")
            replies.append(canonical(envelope([row], None, contract)))
    return replies


def verify_fixture(case, raw_input, contract, replies, expected):
    """Probe the client on a separate instance to expose faulty materialization."""
    client = InMemoryClient(raw_input, contract_id=contract, replies=replies)
    payload_matches = True
    for logical, row in zip(case["pages"], expected.trace):
        result = client.call(row["operation"], row["args"])
        if result.ok and "records" in logical:
            if contract == V1:
                records, cursor = result.value["items"], result.value["next_cursor"]
            else:
                records = result.value["data"]["results"]
                cursor = result.value["pagination"]["continuation"]
            logical_records = [{key: logical_row[key] for key in
                                ("customer_id", "name", "email", "status")}
                               for logical_row in logical["records"]]
            payload_matches &= canonical(records) == canonical(logical_records)
            payload_matches &= canonical(cursor) == canonical(logical["next_cursor"])
    return client.trace, payload_matches


def _lookup_nodes(plan):
    def walk(instructions, path):
        if type(instructions) is not list:
            return
        for index, node in enumerate(instructions):
            if type(node) is not dict:
                continue
            location = f"{path}/{index}"
            if node.get("op") == "lookup":
                yield location, node
            for key in ("ok", "error", "then", "else", "body", "exhausted"):
                yield from walk(node.get(key), f"{location}/{key}")

    return dict(walk(plan.get("body"), "/body"))


def compare_repairs(v1_raw, v2_raw, declared):
    """Allow only root contract and declared version-specific lookup literal edits."""
    try:
        before, after = decode_json(v1_raw), decode_json(v2_raw)
    except Fault as error:
        return {"matches": False, "reason": str(error), "edits": []}
    if (type(before) is not dict or type(after) is not dict
            or before.get("contract_id") != V1 or after.get("contract_id") != V2):
        return {"matches": False, "reason": "WRONG_ARTIFACT_IDENTITY", "edits": []}
    if (type(declared) is not list or not all(type(path) is str for path in declared)
            or len(set(declared)) != len(declared)):
        return {"matches": False, "reason": "INVALID_DECLARATIONS", "edits": []}

    normalized = deepcopy(after)
    original_nodes, revised_nodes = _lookup_nodes(before), _lookup_nodes(normalized)
    edits = []
    for path in declared:
        prior_node, revised_node = original_nodes.get(path), revised_nodes.get(path)
        if prior_node is None or revised_node is None:
            return {"matches": False, "reason": "DECLARATION_IS_NOT_LOOKUP", "edits": edits}
        old, new = prior_node.get("pointer"), revised_node.get("pointer")
        if type(old) is not str or old not in POINTER_CHANGES or POINTER_CHANGES[old] != new:
            return {"matches": False, "reason": "INVALID_POINTER_CHANGE", "edits": edits}
        edits.append({"location": path, "v1": old, "v2": new})
        revised_node["pointer"] = old
    normalized["contract_id"] = V1
    if {edit["v1"] for edit in edits} != set(POINTER_CHANGES):
        return {"matches": False, "reason": "MISSING_REQUIRED_POINTER_CHANGE", "edits": edits}
    matches = canonical(before) == canonical(normalized)
    return {"matches": matches, "reason": None if matches else "OTHER_STRUCTURE_CHANGED",
            "edits": edits}


def worker(request_path, trace_path):
    request = read_json(request_path.read_bytes())
    plan_raw = bytes.fromhex(request["plan"])
    replies = [row["error"] if "error" in row else bytes.fromhex(row["wire"])
               for row in request["replies"]]

    class RecordingClient(InMemoryClient):
        def call(self, operation, args):
            result = super().call(operation, args)
            with trace_path.open("ab") as trace_file:
                trace_file.write(canonical(self.trace[-1]) + b"\n")
            return result

    client = RecordingClient(bytes.fromhex(request["input"]), contract_id=request["contract"],
                             replies=replies)
    try:
        plan = decode_json(plan_raw)
    except Fault as error:
        outcome = Outcome(False, str(error), 0, 0)
    else:
        outcome = execute(plan, client.inputs, task_id=TASK_ID, contract_id=request["contract"],
                          operations=POLICY["operations"], step_limit=MAX_STEPS,
                          call_limit=MAX_CALLS, client=client)
    print(canonical(asdict(outcome)).decode("ascii"))


def supervise(command, trace_path, timeout):
    reason = None
    try:
        result = subprocess.run(command, capture_output=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        reason = "SUPERVISOR_TIMEOUT"
    except OSError:
        reason = "WORKER_START_FAILURE"
    else:
        if result.returncode:
            reason = "WORKER_EXIT_FAILURE"

    trace = []
    try:
        raw = trace_path.read_bytes() if trace_path.exists() else b""
        for line in raw.splitlines(keepends=True):
            if not line.endswith(b"\n"):
                reason = reason or "WORKER_TRACE_INCOMPLETE"
                break
            entry = read_json(line)
            if type(entry) is not dict or entry.get("ordinal") != len(trace) + 1:
                reason = reason or "WORKER_TRACE_INVALID"
                break
            trace.append(entry)
    except (ValueError, OSError, RecursionError):
        reason = reason or "WORKER_TRACE_INVALID"
    if reason:
        return None, trace, reason
    try:
        data = read_json(result.stdout)
        if (type(data) is not dict or set(data) != {"ok", "value", "steps", "calls"}
                or type(data["ok"]) is not bool or type(data["calls"]) is not int
                or type(data["steps"]) is not int):
            raise ValueError("worker shape")
        return Outcome(**data), trace, None
    except (ValueError, RecursionError):
        return None, trace, "WORKER_RESULT_INVALID"


def run_worker(plan_raw, raw_input, contract, replies, timeout):
    with TemporaryDirectory(prefix="adapt-v10-case-") as scratch:
        request_path = Path(scratch) / "request.json"
        trace_path = Path(scratch) / "trace.jsonl"
        request_path.write_bytes(canonical({
            "plan": plan_raw.hex(), "contract": contract, "input": raw_input.hex(),
            "replies": [{"error": item} if type(item) is str else {"wire": item.hex()}
                        for item in replies],
        }))
        return supervise([sys.executable, "-B", str(Path(__file__).resolve()),
                          "--worker", str(request_path), str(trace_path)], trace_path, timeout)


def _script_manifest(replies):
    return [{"error": item} if type(item) is str else {"wire_sha256": digest(item)}
            for item in replies]


def _counts(rows):
    grouped = {}
    for row in rows:
        key = (row["stage"], row["scenario"])
        stats = grouped.setdefault(key, Counter())
        stats["assigned"] += 1
        stats["finished"] += row["execution_status"] == "finished"
        stats["incomplete"] += row["execution_status"] == "incomplete"
        stats["not_run"] += row["execution_status"] == "not_run"
        stats["adjudicated"] += row["adjudication"] in ("candidate_pass", "candidate_fail")
        stats["passed"] += row["adjudication"] == "candidate_pass"
        stats["failed"] += row["adjudication"] == "candidate_fail"
        stats["invalid_fixture"] += row["adjudication"] == "invalid_fixture"
        stats["unadjudicated"] += row["adjudication"] == "unadjudicated"
    return [{"stage": stage, "scenario": scenario, **dict(stats)}
            for (stage, scenario), stats in sorted(grouped.items())]


def evaluate(manifest_raw, v1_raw, v2_raw, timeout=DEFAULT_TIMEOUT, *, executor=run_worker):
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("invalid supervisor deadline")
    manifest = read_json(manifest_raw)
    if (type(manifest) is not dict
            or set(manifest) != {"run_id", "cases", "repair_lookup_locations"}
            or type(manifest["run_id"]) is not str or not manifest["run_id"]
            or type(manifest["cases"]) is not list or not manifest["cases"]):
        raise ValueError("invalid run manifest")
    cases = manifest["cases"]
    repair = compare_repairs(v1_raw, v2_raw, manifest["repair_lookup_locations"])
    plan_bytes = {"v1": v1_raw, "v2": v2_raw}
    plans = {key: digest(raw) for key, raw in plan_bytes.items()}
    sources = (Path(__file__), ROOT / "oracle.py", PACKET / "runtime" / "interpreter.py",
               PACKET / "runtime" / "ir_schema.json", PACKET / "runtime" / "primitive_registry.json",
               PACKET / "public_client" / "client.py", PACKET / "score_case.py",
               PACKET / "evaluation_acceptance_draft.md", PACKET / "public_domain_and_client_draft.md")
    source_hashes = {str(path.relative_to(PACKET)): digest(path.read_bytes()) for path in sources}
    policy = {**POLICY, "supervisor_seconds": str(timeout)}
    policy_hash = digest(canonical(policy))
    identities = Counter(case.get("case_id") for case in cases
                         if type(case) is dict and type(case.get("case_id")) is str)

    rows = []
    for ordinal, case in enumerate(cases, 1):
        case_id = case.get("case_id") if type(case) is dict else None
        scenario = case.get("scenario") if type(case) is dict else None
        case_hash = digest(canonical(case))
        try:
            expected = derive(case)
            if identities[case_id] > 1:
                raise InvalidFixture("duplicate case ID")
        except InvalidFixture as error:
            invalid = str(error)
        else:
            invalid = None
        for stage, (contract, version) in STAGES.items():
            row = {
                "assignment": ordinal, "case_id": case_id if type(case_id) is str else None,
                "scenario": scenario if type(scenario) is str else "invalid",
                "stage": stage, "observed_contract": contract, "plan_sha256": plans[version],
                "case_sha256": case_hash, "runtime_sha256": source_hashes["runtime/interpreter.py"],
                "policy_sha256": policy_hash, "script_sha256": None, "expected_sha256": None,
                "execution_status": "not_run", "adjudication": "invalid_fixture",
                "reason": invalid, "outcome": None, "trace": [], "fixture_precheck_trace": None,
                "expected": None, "diagnostics": None,
            }
            rows.append(row)
            if invalid:
                continue
            stage_expected = Expectation(False, "IDENTITY_MISMATCH", []) if stage == "stale" else expected
            row["expected"] = asdict(stage_expected)
            row["expected_sha256"] = digest(canonical(row["expected"]))
            raw_input = canonical(case["inputs"])
            try:
                replies = script_for(case, contract)
                row["script_sha256"] = digest(canonical(_script_manifest(replies)))
                observed, payload_matches = verify_fixture(case, raw_input, contract, replies, expected)
            except Exception:  # Keep a ledger row if a trusted fixture component fails.
                row.update(execution_status="incomplete", adjudication="unadjudicated",
                           reason="FIXTURE_PREFLIGHT_FAILURE")
                continue
            if canonical(observed) != canonical(expected.trace) or not payload_matches:
                reason = "FIXTURE_TRACE_MISMATCH" if canonical(observed) != canonical(
                    expected.trace) else "FIXTURE_PAYLOAD_MISMATCH"
                row.update(reason=reason, fixture_precheck_trace=observed)
                continue
            try:
                outcome, trace, failure = executor(plan_bytes[version], raw_input, contract,
                                                   replies, timeout)
            except Exception:
                outcome, trace, failure = None, [], "EXECUTOR_FAILURE"
            row["trace"] = trace
            if failure:
                row.update(execution_status="incomplete", adjudication="unadjudicated", reason=failure)
                continue
            verdict = score_finished_case(outcome, trace, expected_ok=stage_expected.ok,
                                          expected_value=stage_expected.value,
                                          expected_trace=stage_expected.trace)
            row.update(execution_status="finished", adjudication=(
                "candidate_pass" if verdict.passed else "candidate_fail"),
                outcome=asdict(outcome), diagnostics={
                    "outcome_mismatch": not verdict.outcome_matches,
                    "trace_mismatch": not verdict.trace_matches,
                    "call_count_mismatch": not verdict.call_count_matches,
                })
    changed_sources = []
    for path in sources:
        key = str(path.relative_to(PACKET))
        try:
            same = digest(path.read_bytes()) == source_hashes[key]
        except OSError:
            same = False
        if not same:
            changed_sources.append(key)
    return {"format": "adapt-v10-custodian/1", "run_id": manifest["run_id"],
            "manifest_sha256": digest(manifest_raw), "plan_sha256": plans,
            "source_sha256": source_hashes, "policy": policy, "policy_sha256": policy_hash,
            "repair_structure": repair, "changed_sources": changed_sources,
            "counts": _counts(rows), "ledger": rows}


def publish(path, report):
    """Publish a complete ledger atomically and refuse to overwrite any existing file."""
    with TemporaryDirectory(prefix=".v10-ledger-", dir=path.parent) as scratch:
        staged = Path(scratch) / "ledger.json"
        with staged.open("wb") as stream:
            stream.write(canonical(report) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.link(staged, path)


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "v1", "v2", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--deadline", type=float, default=DEFAULT_TIMEOUT)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; use a new ledger path")
    try:
        report = evaluate(args.manifest.read_bytes(), args.v1.read_bytes(), args.v2.read_bytes(),
                          timeout=args.deadline)
        publish(args.output, report)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
    print(f"ledger: {args.output}  sha256: {digest(args.output.read_bytes())}")


if __name__ == "__main__":
    main()
