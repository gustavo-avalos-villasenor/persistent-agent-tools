"""Public synthetic client checks. No plan is constructed or executed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "runtime"
sys.path.insert(0, str(RUNTIME))

from interpreter import _copy_json, _project, _sort
from client import InMemoryClient, OPERATION, Rejected, V1, V2, capability_policy
from public_fixtures import (
    MAX_INPUT, PROJECTION, envelope, malformed_pages, maximum_pages, maximum_records, wire,
)

INPUT = b'{"status":"active","page_size":1}'
ARGS = {"status": "active", "limit": 1, "cursor": None}


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def expected_trace(ordinal, operation, args, code=None):
    return {"ordinal": ordinal, "operation": operation, "args": args,
            "result": "error" if code else "ok", "code": code,
            "transport_started": False, "transport_attempts": 0}


def check_trace(client, expected, detail, traces):
    require(wire(client.trace) == wire(expected), detail)
    traces[detail] = client.trace


def input_checks():
    invalid = [
        b'{"status":"ACTIVE","page_size":1}',
        b'{"status":"pending","page_size":1}',
        b'{"status":false,"page_size":1}',
        b'{"status":"active","page_size":true}',
        b'{"status":"active","page_size":1.0}',
        b'{"status":"active","page_size":"1"}',
        b'{"status":"active","page_size":0}',
        b'{"status":"active","page_size":101}',
        b'{"status":"active"}',
        b'{"page_size":1}',
        b'{"status":"active","page_size":1,"extra":0}',
        b'{"status":"inactive","status":"active","page_size":1}',
        b'{"status":"active","page_size":NaN}',
        b'{"status":"\xff","page_size":1}',
        b'[]',
    ]

    def unread():
        raise AssertionError("invalid input must fail before the reply script is read")
        yield None

    for value in invalid:
        try:
            InMemoryClient(value, contract_id=V1, replies=unread())
        except Rejected as error:
            require(str(error) == "INVALID_INPUT", value)
        else:
            raise AssertionError(value)
    client = InMemoryClient(INPUT, contract_id=V1, replies=())
    require(client.inputs == {"status": "active", "page_size": 1} and client.trace == [],
            "lower input bound")
    print(f"PASS entry point: {len(invalid)} invalid inputs rejected, valid lower bound accepted")


def maximum_check(version, traces):
    records = maximum_records()
    pages = maximum_pages(version)
    payloads = [wire(body) for _, body in pages]
    client = InMemoryClient(MAX_INPUT, contract_id=version, replies=payloads)
    require(client.inputs == {"status": "inactive", "page_size": 100}, "maximum input")
    accumulated = []
    expected = []
    for ordinal, (requested_cursor, body) in enumerate(pages, 1):
        # Supply the public fixture's predeclared arguments, independently of the reply.
        args = {"status": "inactive", "limit": 100, "cursor": requested_cursor}
        reply = client.call(OPERATION, args)
        require(reply.ok and wire(reply.value) == wire(body), (version, ordinal, reply.ok))
        page_rows = reply.value["items"] if version == V1 else reply.value["data"]["results"]
        accumulated = _copy_json(accumulated + page_rows)
        expected.append(expected_trace(ordinal, OPERATION, args))
    check_trace(client, expected, version + "/maximum", traces)
    require(accumulated == records, "raw sequence")
    projected = _copy_json(_project(accumulated, PROJECTION))
    ordered = _sort(projected, [{"field": "customer_id", "type": "string", "direction": "asc"}])
    output = _copy_json({"records": ordered, "record_count": 1000, "page_count": 10})
    indices = [index for i in range(499, -1, -1) for index in (i, i + 500)]
    require(len({record["customer_id"] for record in records}) == 500, "equal keys")
    require(len({record["name"] for record in records}) == 1000, "distinct members")
    require(output["records"] == [{key: records[index][key] for key in PROJECTION}
                                   for index in indices], "stable cross-page tie order")
    raw_chars = sum(len(key) + len(value) for row in accumulated for key, value in row.items())
    output_chars = sum(len(key) for key in output) + sum(
        len(key) + len(value) for row in output["records"] for key, value in row.items()
    )
    require((raw_chars, output_chars) == (226_000, 212_029), "text accounting")
    print(f"PASS {version} maximum: 10 invocations, 0 transport, 1000 records, "
          f"500 cross-page ID ties, {raw_chars}/{output_chars} raw/output chars, "
          f"largest page {max(map(len, payloads))} bytes, output sha256 {sha256(wire(output)).hexdigest()}")


def response_checks(version, traces):
    valid, malformed, oversized = malformed_pages(version)
    for cases, code in ((malformed, "MALFORMED_RESPONSE"),
                        (oversized, "RESPONSE_OUT_OF_DOMAIN")):
        for label, response in cases.items():
            client = InMemoryClient(INPUT, contract_id=version, replies=[response])
            result = client.call(OPERATION, ARGS)
            require(not result.ok and result.value == code, (version, label, result))
            check_trace(client, [expected_trace(1, OPERATION, ARGS, code)],
                        version + "/" + label, traces)
    valid_wire = wire(valid)
    pair = [
        wire(envelope(version, [], "")),
        wire(envelope(version, [], "")),
        valid_wire.ljust(1_048_576, b" "),
    ]
    client = InMemoryClient(INPUT, contract_id=version, replies=pair)
    trace = []
    for i, cursor in enumerate((None, "", ""), 1):
        args = {**ARGS, "cursor": cursor}
        reply = client.call(OPERATION, args)
        expected = envelope(version, [], "") if i < 3 else valid
        require(reply.ok and reply.value == expected, (version, i))
        trace.append(expected_trace(i, OPERATION, args))
    check_trace(client, trace, version + "/opaque-cursor", traces)
    empty = envelope(version, [], None)
    client = InMemoryClient(INPUT, contract_id=version, replies=[wire(empty)])
    reply = client.call(OPERATION, ARGS)
    require(reply.ok and reply.value == empty, "empty terminal")
    check_trace(client, [expected_trace(1, OPERATION, ARGS)], version + "/empty-terminal", traces)
    print(f"PASS {version} responses: {len(malformed)} malformed, {len(oversized)} out of domain, "
          "exact byte cap accepted, empty and repeated tokens preserved, empty terminal accepted")


def request_and_error_checks(traces):
    client = InMemoryClient(INPUT, contract_id=V1,
                            replies=["CLIENT_TIMEOUT", "TRANSPORT_ERROR", "HTTP_ERROR"])
    invalid = [
        ("other", ARGS),
        (OPERATION, {**ARGS, "status": "inactive"}),
        (OPERATION, {**ARGS, "status": 3}),
        (OPERATION, {**ARGS, "limit": 2}),
        (OPERATION, {**ARGS, "limit": True}),
        (OPERATION, {**ARGS, "limit": 101}),
        (OPERATION, {**ARGS, "cursor": False}),
        (OPERATION, {**ARGS, "cursor": "x" * 65}),
        (OPERATION, {**ARGS, "cursor": "\ud800"}),
        (OPERATION, {**ARGS, "extra": "synthetic"}),
        (OPERATION, {"status": "active", "limit": 1}),
    ]
    invocations = [(op, args, "INVALID_REQUEST") for op, args in invalid]
    invocations += [(OPERATION, ARGS, code)
                    for code in ("CLIENT_TIMEOUT", "TRANSPORT_ERROR", "HTTP_ERROR", "SCRIPT_EXHAUSTED")]
    expected = []
    for i, (op, args, code) in enumerate(invocations, 1):
        result = client.call(op, args)
        require(not result.ok and result.value == code, (i, result))
        expected.append(expected_trace(i, op, args, code))
    check_trace(client, expected, "requests-and-injected-errors", traces)
    trace_copy = client.trace
    trace_copy[0]["args"]["status"] = "modified"
    require(client.trace[0]["args"]["status"] == "active", "trace snapshot")
    require(capability_policy() == {
        OPERATION: {"status": "string", "limit": "integer", "cursor": "string_or_null"}
    }, "capability signature")
    print(f"PASS request guards: {len(invalid)} invalid invocations, "
          "3 scripted errors, 1 script-exhaustion diagnostic, trace snapshots isolated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", action="store_true", help="print all exact invocation traces")
    options = parser.parse_args()
    for path in [RUNTIME / "interpreter.py", *(HERE / name for name in
                 ("client.py", "public_fixtures.py", "check.py"))]:
        print("sha256", sha256(path.read_bytes()).hexdigest(), path.name)
    traces = {}
    input_checks()
    for version in (V1, V2):
        maximum_check(version, traces)
        response_checks(version, traces)
    request_and_error_checks(traces)
    print(f"PASS {len(traces)} trace groups, {sum(map(len, traces.values()))} exact invocations, "
          "0 transport attempts")
    if options.trace:
        for label, trace in traces.items():
            print(json.dumps({"case": label, "trace": trace}, ensure_ascii=True))


if __name__ == "__main__":
    main()
