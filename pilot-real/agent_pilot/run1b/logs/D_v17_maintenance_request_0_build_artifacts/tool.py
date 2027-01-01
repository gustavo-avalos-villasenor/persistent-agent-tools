#!/usr/bin/env python3
"""Create a corrective Odoo maintenance request for a named equipment item."""
import json
import os
import sys
import urllib.error
import urllib.request


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def rpc(url, service, method, args, request_id):
    payload = {"jsonrpc": "2.0", "method": "call", "params": {
        "service": service, "method": method, "args": args}, "id": request_id}
    request = urllib.request.Request(
        url + "/jsonrpc", data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        fail("Odoo request failed: " + str(exc))
    if result.get("error"):
        fail("Odoo RPC error: " + result["error"].get("message", "unknown error"))
    return result.get("result")


def main():
    if len(sys.argv) != 2:
        fail("usage: python3 tool.py '<json params>'")
    try:
        params = json.loads(sys.argv[1])
    except (ValueError, TypeError) as exc:
        fail("invalid JSON params: " + str(exc))
    if not isinstance(params, dict) or set(params) != {"title", "equipment", "priority"}:
        fail("params must contain exactly title, equipment, and priority")
    if not isinstance(params["title"], str) or not params["title"].strip():
        fail("title must be a non-empty string")
    if not isinstance(params["equipment"], str) or not params["equipment"].strip():
        fail("equipment must be a non-empty string")
    if type(params["priority"]) is not int or params["priority"] not in range(4):
        fail("priority must be an integer from 0 to 3")

    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        username = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
    except KeyError as exc:
        fail("missing environment variable: " + str(exc))
    uid = rpc(url, "common", "authenticate", [db, username, password, {}], 1)
    if not uid:
        fail("Odoo authentication failed")

    def execute(model, method, call_args, kwargs=None):
        return rpc(url, "object", "execute_kw",
                   [db, uid, password, model, method, call_args, kwargs or {}], 2)

    equipment_ids = execute("maintenance.equipment", "search",
                            [[("name", "=", params["equipment"])]], {"limit": 2})
    if len(equipment_ids) != 1:
        fail("equipment name must match exactly one active equipment record")
    request_id = execute("maintenance.request", "create", [{
        "name": params["title"],
        "equipment_id": equipment_ids[0],
        "maintenance_type": "corrective",
        "priority": str(params["priority"]),
    }])
    print(json.dumps({"result": request_id}, separators=(",", ":")))


if __name__ == "__main__":
    main()
