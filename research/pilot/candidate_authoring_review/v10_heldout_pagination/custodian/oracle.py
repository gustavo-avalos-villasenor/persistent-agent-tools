"""Expected outcomes and request traces derived solely from logical case data."""
from dataclasses import dataclass

OPERATION = "crm.customers.list"
SCENARIOS = {"success", "cycle", "response_error", "client_error", "request_limit"}
ERROR_LABELS = {"cycle": "CRM_CURSOR_CYCLE", "response_error": "CRM_RESPONSE_ERROR",
                "client_error": "CRM_CLIENT_ERROR", "request_limit": "CRM_REQUEST_LIMIT"}
FAULTS = {
    "missing_status": ("response_error", "MALFORMED_RESPONSE"),
    "wrong_status": ("response_error", "MALFORMED_RESPONSE"),
    "invalid_json": ("response_error", "MALFORMED_RESPONSE"),
    "long_field": ("response_error", "RESPONSE_OUT_OF_DOMAIN"),
    "timeout": ("client_error", "CLIENT_TIMEOUT"),
    "transport_error": ("client_error", "TRANSPORT_ERROR"),
    "http_error": ("client_error", "HTTP_ERROR"),
}
FIELDS = ("customer_id", "name", "email")


class InvalidFixture(ValueError):
    """Logical case is outside the supported fixture schema or scenario."""


@dataclass(frozen=True)
class Expectation:
    ok: bool
    value: object
    trace: list


def fields(value, *keys):
    return type(value) is dict and value.keys() == set(keys)


def bounded(value):
    return (type(value) is str and len(value) <= 64
            and all(not 0xD800 <= ord(char) <= 0xDFFF for char in value))


def derive(case):
    """Use only ordered logical pages, never runtime/client output or primitives."""
    if not fields(case, "case_id", "scenario", "inputs", "pages"):
        raise InvalidFixture("invalid case fields")
    if not bounded(case["case_id"]) or not case["case_id"]:
        raise InvalidFixture("invalid case ID")
    scenario = case["scenario"]
    if type(scenario) is not str or scenario not in SCENARIOS:
        raise InvalidFixture("unknown scenario")
    inputs = case["inputs"]
    if (not fields(inputs, "status", "page_size")
            or inputs["status"] not in ("active", "inactive")
            or type(inputs["page_size"]) is not int or not 1 <= inputs["page_size"] <= 100):
        raise InvalidFixture("invalid input domain")
    pages = case["pages"]
    if type(pages) is not list or not 1 <= len(pages) <= 10:
        raise InvalidFixture("expected one through ten logical replies")

    trace, records = [], []
    cursors, identities = set(), set()
    cursor = None
    terminal = None
    for index, page in enumerate(pages, 1):
        if terminal is not None:
            raise InvalidFixture("reply after the logical stopping point")
        code = None
        if fields(page, "fault"):
            fault = page["fault"]
            if type(fault) is not str or fault not in FAULTS:
                raise InvalidFixture("unknown designated fault")
            terminal, code = FAULTS[fault]
        elif fields(page, "records", "next_cursor"):
            rows = page["records"]
            token = page["next_cursor"]
            if (type(rows) is not list or len(rows) > inputs["page_size"]
                    or (token is not None and not bounded(token))):
                raise InvalidFixture("nominal page outside supported domain")
            for row in rows:
                if (not fields(row, "row_id", *FIELDS, "status")
                        or row["status"] != inputs["status"]
                        or not all(bounded(row[key]) for key in ("row_id", *FIELDS))
                        or not row["row_id"] or row["row_id"] in identities):
                    raise InvalidFixture("nominal row outside domain or duplicate row identity")
                identities.add(row["row_id"])
                records.append({key: row[key] for key in FIELDS})
            if token is None:
                terminal = "success"
            elif token in cursors:
                terminal = "cycle"
            elif index == 10:
                terminal = "request_limit"
            cursors.add(token)
        else:
            raise InvalidFixture("invalid logical reply")
        trace.append({
            "ordinal": index, "operation": OPERATION,
            "args": {"status": inputs["status"], "limit": inputs["page_size"], "cursor": cursor},
            "result": "error" if code is not None else "ok", "code": code,
            "transport_started": False, "transport_attempts": 0,
        })
        if terminal is None:
            cursor = token
    if terminal != scenario:
        raise InvalidFixture("declared scenario differs from logical stopping point")
    if terminal != "success":
        return Expectation(False, ERROR_LABELS[terminal], trace)
    if not records and len(trace) != 1:
        raise InvalidFixture("empty directory must end on the first page")
    # Built-in sort is stable, so ties retain the original flattened page order.
    records.sort(key=lambda row: row["customer_id"])
    return Expectation(True, {"records": records, "record_count": len(records),
                              "page_count": len(trace)}, trace)
