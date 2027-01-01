#!/usr/bin/env python3
"""Count active Odoo product templates that are consumables."""

import json
import os
import sys
import xmlrpc.client


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        fail("expected exactly one JSON params argument")
    try:
        params = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        fail("invalid JSON params: %s" % exc)
    if params != {}:
        fail("params must be an empty JSON object")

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
        count = models.execute_kw(
            db,
            uid,
            password,
            "product.template",
            "search_count",
            [[("active", "=", True), ("type", "=", "consu")]],
        )
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: %s" % exc)

    print(json.dumps({"result": int(count)}, separators=(",", ":")))


if __name__ == "__main__":
    main()
