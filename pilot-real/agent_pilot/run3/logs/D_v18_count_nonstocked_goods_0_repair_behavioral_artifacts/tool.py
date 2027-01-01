#!/usr/bin/env python3
"""Count active consumable product templates in Odoo."""

import json
import os
import sys
import urllib.parse
import xmlrpc.client


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def endpoint(base, suffix):
    return base.rstrip("/") + suffix


def main():
    if len(sys.argv) != 2:
        fail("expected one JSON params argument")
    try:
        params = json.loads(sys.argv[1])
    except (TypeError, ValueError) as exc:
        fail("invalid JSON params: " + str(exc))
    if params != {}:
        fail("params must be an empty object")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    base = os.environ["ODOO_URL"]
    try:
        common = xmlrpc.client.ServerProxy(endpoint(base, "/xmlrpc/2/common"))
        uid = common.authenticate(
            os.environ["ODOO_DB"], os.environ["ODOO_USER"],
            os.environ["ODOO_PASSWORD"], {}
        )
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(endpoint(base, "/xmlrpc/2/object"))
        count = models.execute_kw(
            os.environ["ODOO_DB"], uid, os.environ["ODOO_PASSWORD"],
            "product.template", "search_count",
            [[
                ("active", "=", True),
                ("type", "=", "consu"),
                ("is_storable", "=", False),
            ]],
        )
        print(json.dumps({"result": int(count)}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: " + str(exc))


if __name__ == "__main__":
    main()
