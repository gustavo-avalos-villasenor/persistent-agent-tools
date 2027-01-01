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
    except Exception as exc:
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    title = params.get("title")
    equipment = params.get("equipment")
    priority = params.get("priority")
    if not isinstance(title, str) or not title:
        fail("title must be a non-empty string")
    if not isinstance(equipment, str) or not equipment:
        fail("equipment must be a non-empty string")
    if isinstance(priority, bool) or not isinstance(priority, int) or priority < 0 or priority > 3:
        fail("priority must be an integer from 0 to 3")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    url = os.environ["ODOO_URL"].rstrip("/")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    try:
        uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        db, password = os.environ["ODOO_DB"], os.environ["ODOO_PASSWORD"]
        found = models.execute_kw(db, uid, password, "maintenance.equipment", "search", [[("name", "=", equipment)]], {"limit": 2})
        if len(found) != 1:
            fail("equipment must match exactly one record")
        values = {"name": title, "equipment_id": found[0], "maintenance_type": "corrective", "priority": str(priority)}
        request_id = models.execute_kw(db, uid, password, "maintenance.request", "create", [values])
        print(json.dumps({"result": request_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
