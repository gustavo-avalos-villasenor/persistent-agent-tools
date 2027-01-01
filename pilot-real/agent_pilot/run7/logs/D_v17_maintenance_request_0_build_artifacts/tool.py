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
    required = ("title", "equipment", "maintenance_type", "priority")
    if any(key not in params for key in required):
        fail("missing required parameter")
    title = params["title"]
    equipment = params["equipment"]
    maintenance_type = params["maintenance_type"]
    priority = params["priority"]
    if not isinstance(title, str) or not title:
        fail("title must be a non-empty string")
    if not isinstance(equipment, str) or not equipment:
        fail("equipment must be a non-empty string")
    if maintenance_type not in ("corrective", "preventive"):
        fail("maintenance_type must be corrective or preventive")
    if isinstance(priority, bool) or not isinstance(priority, int) or priority not in range(4):
        fail("priority must be an integer from 0 through 3")
    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
    except KeyError as exc:
        fail("missing environment variable: " + exc.args[0])
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        fail("Odoo authentication failed")
    ids = models.execute_kw(db, uid, password, "maintenance.equipment", "search",
                            [[("name", "=", equipment)]], {"limit": 2})
    if len(ids) != 1:
        fail("equipment name must match exactly one record")
    request_id = models.execute_kw(
        db, uid, password, "maintenance.request", "create",
        [{"name": title, "equipment_id": ids[0],
          "maintenance_type": maintenance_type, "priority": str(priority)}])
    print(json.dumps({"result": request_id}, separators=(",", ":")))


if __name__ == "__main__":
    main()
