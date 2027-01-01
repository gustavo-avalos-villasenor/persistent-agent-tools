"""Public deterministic data for boundary checks only."""
import json

from client import V1

MAX_INPUT = b'{"status":"inactive","page_size":100}'
PROJECTION = {"customer_id": "string", "name": "string", "email": "string"}


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def envelope(contract, rows, cursor):
    if contract == V1:
        return {"items": rows, "next_cursor": cursor}
    return {"data": {"results": rows}, "pagination": {"continuation": cursor}}


def maximum_records():
    prefix = "\U0001f680" * 63
    return [
        {
            "customer_id": prefix + chr(0x10000 + 499 - (i % 500)),
            "name": prefix + chr(0x10400 + i),
            "email": prefix + chr(0x10800 + i),
            "status": "inactive",
        }
        for i in range(1000)
    ]


def maximum_pages(contract):
    rows = maximum_records()
    # Nine distinct opaque tokens, including an empty one and full-width tokens.
    tokens = [None, ""] + ["\U0001f680" * 63 + chr(0x10000 + i) for i in range(8)] + [None]
    return [
        (tokens[i], envelope(contract, rows[i * 100:(i + 1) * 100], tokens[i + 1]))
        for i in range(10)
    ]


def malformed_pages(contract):
    row = dict(customer_id="c", name="N", email="e", status="active")
    valid = envelope(contract, [row], None)
    cases = {
        "missing-status": wire(envelope(contract, [{k: v for k, v in row.items()
                                                    if k != "status"}], None)),
        "wrong-status": wire(envelope(contract, [{**row, "status": "inactive"}], None)),
        "invalid-status": wire(envelope(contract, [{**row, "status": True}], None)),
        "extra-envelope-key": wire({**valid, "extra": 1}),
        "extra-record-key": wire(envelope(contract, [{**row, "extra": 1}], None)),
        "invalid-record-type": wire(envelope(contract, [False], None)),
        "invalid-field-type": wire(envelope(contract, [{**row, "email": 1}], None)),
        "invalid-continuation-type": wire(envelope(contract, [row], False)),
        "list-over-request-limit": wire(envelope(contract, [row] * 2, None)),
        "surrogate-field": wire(envelope(contract, [{**row, "name": "\ud800"}], None)),
        "surrogate-cursor": wire(envelope(contract, [row], "\udfff")),
        "duplicate-key": b'{"same":1,"same":2}',
        "invalid-utf8": b'"\xff"',
        "truncated-json": b'{"broken":',
        "wrong-envelope": wire(envelope("other" if contract == V1 else V1, [row], None)),
    }
    oversized = {
        "long-field": wire(envelope(contract, [{**row, "name": "猫" * 65}], None)),
        "long-cursor": wire(envelope(contract, [row], "🛰" * 65)),
        "oversize-wire": wire(valid).ljust(1_048_577, b" "),
    }
    return valid, cases, oversized
