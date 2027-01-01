#!/usr/bin/env python3
"""Create an Odoo corrective maintenance request."""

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
        if not isinstance(params, dict):
            raise ValueError("parameters must be a JSON object")
        title = params["title"]
        equipment = params["equipment"]
        priority = params["priority"]
        maintenance_type = params.get("maintenance_type", "corrective")
        if not isinstance(title, str) or not title:
            raise ValueError("title must be a non-empty string")
        if not isinstance(equipment, str) or not equipment:
            raise ValueError("equipment must be a non-empty string")
        if isinstance(priority, int):
            priority = str(priority)
        if priority not in {"0", "1", "2", "3"}:
            raise ValueError("priority must be 0, 1, 2, or 3")
        if maintenance_type != "corrective":
            raise ValueError("maintenance_type must be corrective")
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        fail("invalid parameters: " + str(exc))

    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        found = models.execute_kw(db, uid, password, "maintenance.equipment", "search", [[("name", "=", equipment)]], {"limit": 2})
        if not found:
            fail("equipment not found: " + equipment)
        if len(found) > 1:
            fail("equipment name is not unique: " + equipment)
        request_id = models.execute_kw(
            db, uid, password, "maintenance.request", "create",
            [{"name": title, "equipment_id": found[0], "priority": priority,
              "maintenance_type": maintenance_type}],
        )
        print(json.dumps({"result": request_id}, separators=(",", ":")))
    except KeyError as exc:
        fail("missing environment variable: " + str(exc))
    except xmlrpc.client.Fault as exc:
        fail("Odoo error: " + exc.faultString)
    except OSError as exc:
        fail("connection error: " + str(exc))


if __name__ == "__main__":
    main()
