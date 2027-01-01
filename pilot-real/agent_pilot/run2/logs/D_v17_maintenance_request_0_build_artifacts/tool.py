#!/usr/bin/env python3
"""Create a corrective Odoo maintenance request."""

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
        fail("priority must be an integer from 0 through 3")

    url = os.environ.get("ODOO_URL")
    db = os.environ.get("ODOO_DB")
    user = os.environ.get("ODOO_USER")
    password = os.environ.get("ODOO_PASSWORD")
    if not all((url, db, user, password)):
        fail("ODOO_URL, ODOO_DB, ODOO_USER and ODOO_PASSWORD are required")

    try:
        common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common")
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object")
        equipment_ids = models.execute_kw(
            db, uid, password, "maintenance.equipment", "search",
            [[("name", "=", equipment)]], {"limit": 2})
        if len(equipment_ids) != 1:
            fail("expected exactly one equipment named %r, found %d" % (equipment, len(equipment_ids)))
        request_id = models.execute_kw(
            db, uid, password, "maintenance.request", "create",
            [{"name": title, "equipment_id": equipment_ids[0],
              "maintenance_type": "corrective", "priority": str(priority)}])
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: %s" % exc)
    print(json.dumps({"result": request_id}, separators=(",", ":")))


if __name__ == "__main__":
    main()
