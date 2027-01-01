#!/usr/bin/env python3
"""Create a corrective Odoo maintenance request from JSON parameters."""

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
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict) or set(params) != {"title", "equipment", "priority"}:
        fail("params must contain exactly title, equipment, and priority")
    title, equipment, priority = params["title"], params["equipment"], params["priority"]
    if not isinstance(title, str) or not title.strip():
        fail("title must be a non-empty string")
    if not isinstance(equipment, str) or not equipment.strip():
        fail("equipment must be a non-empty string")
    if type(priority) is not int or not 0 <= priority <= 3:
        fail("priority must be an integer from 0 through 3")

    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        username = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, username, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        matches = models.execute_kw(
            db, uid, password, "maintenance.equipment", "search_read",
            [[("name", "=", equipment)]],
            {"fields": ["id", "name", "serial_no"], "limit": 100, "order": "id"},
        )
        if not matches:
            fail("no equipment named %r" % equipment)
        if len(matches) == 1:
            selected = matches[0]
        else:
            open_requests = models.execute_kw(
                db, uid, password, "maintenance.request", "search_read",
                [[("equipment_id", "in", [record["id"] for record in matches]),
                  ("done", "=", False), ("archive", "=", False)]],
                {"fields": ["equipment_id", "id"], "limit": 1000, "order": "id"},
            )
            active_ids = {record["equipment_id"][0] for record in open_requests
                          if record.get("equipment_id")}
            candidates = [record for record in matches if record["id"] in active_ids]
            if not candidates:
                fail("no equipment named %r with open maintenance requests" % equipment)
            if len(candidates) != 1:
                fail("expected one equipment named %r with open maintenance requests; found %d" %
                     (equipment, len(candidates)))
            selected = candidates[0]
        request_id = models.execute_kw(
            db, uid, password, "maintenance.request", "create",
            [{"name": title, "equipment_id": selected["id"],
              "maintenance_type": "corrective", "priority": str(priority)}],
        )
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))
    print(json.dumps({"result": request_id}, separators=(",", ":")))


if __name__ == "__main__":
    main()
