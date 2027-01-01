#!/usr/bin/env python3
"""Create one Odoo maintenance request from environment credentials.

Required environment variables: ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD.
"""
import os
import sys
import xmlrpc.client


def main():
    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise SystemExit("Missing environment variable(s): " + ", ".join(missing))

    base = os.environ["ODOO_URL"].rstrip("/")
    common = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/common", allow_none=True)
    models = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/object", allow_none=True)
    uid = common.authenticate(
        os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {}
    )
    if not uid:
        raise SystemExit("Odoo authentication failed")

    db, password = os.environ["ODOO_DB"], os.environ["ODOO_PASSWORD"]
    equipment_name = "Hydraulic Press P-101"
    equipment_ids = models.execute_kw(
        db, uid, password, "maintenance.equipment", "search",
        [[("name", "=", equipment_name)]], {"limit": 2}
    )
    if len(equipment_ids) != 1:
        raise SystemExit(
            f"Expected exactly one equipment named {equipment_name!r}; found {len(equipment_ids)}"
        )

    vals = {
        "name": "pilot11241113 inspection 0 S",
        "equipment_id": equipment_ids[0],
        "maintenance_type": "corrective",
        "priority": "0",
    }
    request_id = models.execute_kw(
        db, uid, password, "maintenance.request", "create", [vals]
    )
    print(request_id)


if __name__ == "__main__":
    main()
