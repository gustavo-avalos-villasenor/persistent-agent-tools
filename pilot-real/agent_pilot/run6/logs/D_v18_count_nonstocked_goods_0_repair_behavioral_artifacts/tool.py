#!/usr/bin/env python3
"""Count active, non-stocked physical product templates in Odoo."""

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

    active_only = params.get("active_only", True)
    product_types = params.get("product_types", ["consu"])
    if not isinstance(active_only, bool):
        fail("active_only must be boolean")
    if (not isinstance(product_types, list) or
            not product_types or
            any(not isinstance(value, str) for value in product_types)):
        fail("product_types must be a non-empty array of strings")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))

    url = os.environ["ODOO_URL"].rstrip("/")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    try:
        uid = common.authenticate(
            os.environ["ODOO_DB"], os.environ["ODOO_USER"],
            os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        domain = []
        if active_only:
            domain.append(["active", "=", True])
        domain.append(["type", "in", product_types])
        # In current Odoo versions, consumable goods can be either stocked or
        # non-stocked.  ``is_storable`` is the authoritative inventory-tracking
        # flag; non-stocked goods are explicitly false.
        domain.append(["is_storable", "=", False])
        result = models.execute_kw(
            os.environ["ODOO_DB"], uid, os.environ["ODOO_PASSWORD"],
            "product.template", "search_count", [domain])
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: %s" % exc)

    print(json.dumps({"result": int(result)}, separators=(",", ":")))


if __name__ == "__main__":
    main()
