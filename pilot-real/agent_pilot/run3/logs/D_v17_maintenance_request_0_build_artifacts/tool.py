#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        fail("usage: python3 tool.py '<json params>'")
    try:
        params = json.loads(sys.argv[1])
    except (TypeError, json.JSONDecodeError) as exc:
        fail("invalid JSON parameters: %s" % exc)
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    title = params.get("title")
    equipment = params.get("equipment")
    priority = params.get("priority")
    if not isinstance(title, str) or not title:
        fail("title must be a non-empty string")
    if not isinstance(equipment, str) or not equipment:
        fail("equipment must be a non-empty string")
    if isinstance(priority, bool) or not isinstance(priority, int) or priority not in range(4):
        fail("priority must be an integer from 0 to 3")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))

    url = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    user = os.environ["ODOO_USER"]
    password = os.environ["ODOO_PASSWORD"]
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        matches = models.execute_kw(
            db, uid, password, "maintenance.equipment", "search_read",
            [[("name", "=", equipment)]], {"fields": ["id", "name"], "limit": 2})
        if len(matches) != 1:
            fail("equipment name did not resolve uniquely")
        request_id = models.execute_kw(
            db, uid, password, "maintenance.request", "create",
            [{"name": title, "equipment_id": matches[0]["id"],
              "priority": str(priority), "maintenance_type": "corrective"}])
        if not isinstance(request_id, int):
            fail("Odoo returned an invalid request id")
        print(json.dumps({"result": request_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: %s" % exc)


if __name__ == "__main__":
    main()
