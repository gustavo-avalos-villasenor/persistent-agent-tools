"""Trusted in-memory capability for the public v10 CRM boundary."""
from copy import deepcopy
import json

from interpreter import ClientResult, Fault, _copy_json

TASK_ID = "CRM-PG-01"
V1 = "crm-customers-list-v1"
V2 = "crm-customers-list-v2"
OPERATION = "crm.customers.list"
MAX_BODY_BYTES = 1_048_576
MAX_SCALARS = 64
STATUSES = ("active", "inactive")
ROW_FIELDS = ("customer_id", "name", "email", "status")
SCRIPT_ERRORS = ("CLIENT_TIMEOUT", "TRANSPORT_ERROR", "HTTP_ERROR")


class Rejected(ValueError):
    """A boundary rejection carrying only a stable code."""


def capability_policy():
    return {OPERATION: {"status": "string", "limit": "integer", "cursor": "string_or_null"}}


def _decode(raw, invalid, oversized):
    if type(raw) is not bytes:
        raise Rejected(invalid)
    if len(raw) > MAX_BODY_BYTES:
        raise Rejected(oversized)

    def pairs(entries):
        value = {}
        for key, item in entries:
            if key in value:
                raise Rejected(invalid)
            value[key] = item
        return value

    def bad_number(_):
        raise Rejected(invalid)

    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                          parse_float=bad_number, parse_constant=bad_number)
    except Rejected:
        raise
    except (ValueError, RecursionError):
        raise Rejected(invalid) from None


def _has_keys(value, *keys):
    return type(value) is dict and value.keys() == set(keys)


def validate_input(raw):
    """Validate input bytes before creating the capability or running a plan."""
    value = _decode(raw, "INVALID_INPUT", "INVALID_INPUT")
    if not (_has_keys(value, "status", "page_size")
            and type(value["status"]) is str and value["status"] in STATUSES
            and type(value["page_size"]) is int and 1 <= value["page_size"] <= 100):
        raise Rejected("INVALID_INPUT")
    return value


def _scalar_string(value):
    return type(value) is str and not any(0xD800 <= ord(char) <= 0xDFFF for char in value)


def _bounded_string(value, invalid):
    if not _scalar_string(value):
        raise Rejected(invalid)
    if len(value) > MAX_SCALARS:
        raise Rejected("RESPONSE_OUT_OF_DOMAIN")


def _response(raw, contract_id, status, limit):
    malformed = "MALFORMED_RESPONSE"
    body = _decode(raw, malformed, "RESPONSE_OUT_OF_DOMAIN")
    if contract_id == V1:
        if not _has_keys(body, "items", "next_cursor"):
            raise Rejected(malformed)
        rows, cursor = body["items"], body["next_cursor"]
    else:  # The constructor has already checked the host's contract ID.
        if not (_has_keys(body, "data", "pagination") and _has_keys(body["data"], "results")
                and _has_keys(body["pagination"], "continuation")):
            raise Rejected(malformed)
        rows, cursor = body["data"]["results"], body["pagination"]["continuation"]

    if type(rows) is not list or len(rows) > limit:
        raise Rejected(malformed)
    if cursor is not None:
        _bounded_string(cursor, malformed)
    for row in rows:
        if not _has_keys(row, *ROW_FIELDS) or row["status"] != status:
            raise Rejected(malformed)
        for key in ROW_FIELDS[:-1]:
            _bounded_string(row[key], malformed)
    return body


class InMemoryClient:
    """Consume one host-supplied reply per valid invocation, in script order."""

    def __init__(self, raw_input, *, contract_id, replies):
        self._inputs = validate_input(raw_input)
        if contract_id not in (V1, V2):
            raise ValueError("unknown host contract")
        self._contract_id = contract_id
        self._replies = tuple(replies)
        if any(type(reply) is not bytes and
               (type(reply) is not str or reply not in SCRIPT_ERRORS)
               for reply in self._replies):
            raise ValueError("invalid scripted reply")
        self._reply_index = 0
        self._trace = []

    @property
    def inputs(self):
        return self._inputs.copy()

    @property
    def trace(self):
        return deepcopy(self._trace)

    def _result(self, operation, args):
        if not (operation == OPERATION and _has_keys(args, "status", "limit", "cursor")
                and args["status"] == self._inputs["status"]
                and type(args["limit"]) is int and args["limit"] == self._inputs["page_size"]):
            return ClientResult(False, "INVALID_REQUEST")
        cursor = args["cursor"]
        if cursor is not None and not (_scalar_string(cursor) and len(cursor) <= MAX_SCALARS):
            return ClientResult(False, "INVALID_REQUEST")
        if self._reply_index == len(self._replies):
            return ClientResult(False, "SCRIPT_EXHAUSTED")

        reply = self._replies[self._reply_index]
        self._reply_index += 1
        if type(reply) is str:
            return ClientResult(False, reply)
        try:
            body = _response(reply, self._contract_id, args["status"], args["limit"])
        except Rejected as rejection:
            return ClientResult(False, str(rejection))
        return ClientResult(True, body)

    def call(self, operation, args):
        # The runtime supplies bounded plain JSON. Also guard direct Python calls.
        try:
            args_snapshot = _copy_json(args)
            operation_snapshot = _copy_json(operation)
        except Fault:
            args_snapshot = None
            operation_snapshot = None
            result = ClientResult(False, "INVALID_REQUEST")
        else:
            result = self._result(operation_snapshot, args_snapshot)
        self._trace.append({
            "ordinal": len(self._trace) + 1,
            "operation": operation_snapshot,
            "args": args_snapshot,
            "result": "ok" if result.ok else "error",
            "code": None if result.ok else result.value,
            "transport_started": False,
            "transport_attempts": 0,
        })
        return result
