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
        fail("expected one JSON parameter argument")
    try:
        params = json.loads(sys.argv[1])
    except (TypeError, json.JSONDecodeError) as exc:
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    title = params.get("title")
    equipment_name = params.get("equipment_name")
    priority = params.get("priority")
    if not isinstance(title, str) or not title:
        fail("title must be a non-empty string")
    if not isinstance(equipment_name, str) or not equipment_name:
        fail("equipment_name must be a non-empty string")
    if priority not in (0, 1, 2, 3):
        fail("priority must be an integer from 0 through 3")

    url = os.environ.get("ODOO_URL")
    db = os.environ.get("ODOO_DB")
    user = os.environ.get("ODOO_USER")
    password = os.environ.get("ODOO_PASSWORD")
    if not all((url, db, user, password)):
        fail("ODOO_URL, ODOO_DB, ODOO_USER and ODOO_PASSWORD are required")

    common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})
    if not uid:
        fail("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object")
    args = [["name", "=", equipment_name]]
    equipment_ids = models.execute_kw(
        db, uid, password, "maintenance.equipment", "search",
        [args], {"limit": 2},
    )
    if len(equipment_ids) != 1:
        fail("equipment name must match exactly one record")
    request_id = models.execute_kw(
        db, uid, password, "maintenance.request", "create",
        [{"name": title, "equipment_id": equipment_ids[0],
          "maintenance_type": "corrective", "priority": str(priority)}],
    )
    print(json.dumps({"result": request_id}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except xmlrpc.client.Fault as exc:
        fail("Odoo error: " + str(exc))
    except (OSError, xmlrpc.client.ProtocolError, ValueError) as exc:
        fail("connection or value error: " + str(exc))
