#!/usr/bin/env python3
"""Create and verify one Odoo corrective maintenance request.

Credentials and connection details are read only from ODOO_URL, ODOO_DB,
ODOO_USER, and ODOO_PASSWORD.
"""
import json
import os
import sys
import argparse
from urllib.request import Request, urlopen


def rpc(url, service, method, args):
    payload = {"jsonrpc": "2.0", "method": "call",
               "params": {"service": service, "method": method, "args": args},
               "id": 1}
    req = Request(url.rstrip("/") + "/jsonrpc",
                  data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req) as response:
        result = json.load(response)
    if result.get("error"):
        raise RuntimeError(result["error"])
    return result["result"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--equipment", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--priority", choices=["0", "1", "2", "3"], required=True)
    options = parser.parse_args()
    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise SystemExit("Missing environment variables: " + ", ".join(missing))
    url, db, user, password = (os.environ[key] for key in required)
    uid = rpc(url, "common", "authenticate", [db, user, password, {}])
    if not uid:
        raise SystemExit("Odoo authentication failed")

    def execute(model, method, args, kwargs=None):
        return rpc(url, "object", "execute_kw",
                   [db, uid, password, model, method, args, kwargs or {}])

    equipment_name = options.equipment
    title = options.title
    equipment_ids = execute("maintenance.equipment", "search",
                            [[("name", "=", equipment_name)]], {"limit": 2})
    if len(equipment_ids) != 1:
        raise SystemExit(f"Expected exactly one equipment match, found {len(equipment_ids)}")
    equipment_id = equipment_ids[0]

    request_id = execute("maintenance.request", "create", [{
        "name": title,
        "equipment_id": equipment_id,
        "maintenance_type": "corrective",
            "priority": options.priority,
    }])
    record = execute("maintenance.request", "read", [[request_id]], {
        "fields": ["name", "equipment_id", "maintenance_type", "priority"]
    })
    if len(record) != 1:
        raise SystemExit("Created request could not be read back")
    verified = record[0]
    if (verified.get("name") != title or
            verified.get("maintenance_type") != "corrective" or
            verified.get("priority") != options.priority or
            verified.get("equipment_id", [None])[0] != equipment_id):
        raise SystemExit("Created request did not match requested values: " + json.dumps(verified))
    print(json.dumps({"id": request_id, "record": verified}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
