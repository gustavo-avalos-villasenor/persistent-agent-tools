#!/usr/bin/env python3
"""Count product templates matching a small, deterministic Odoo domain."""

import json
import os
import sys
import xmlrpc.client


PRODUCT_TYPES = {"consu", "service"}


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        fail("expected exactly one JSON parameter argument")
    try:
        params = json.loads(sys.argv[1])
    except (TypeError, json.JSONDecodeError) as exc:
        fail("invalid JSON parameters: %s" % exc)
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    active = params.get("active", True)
    product_type = params.get("product_type", "consu")
    if not isinstance(active, bool):
        fail("active must be a boolean")
    if product_type not in PRODUCT_TYPES:
        fail("product_type must be one of: consu, service")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))

    url = os.environ["ODOO_URL"].rstrip("/")
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(
            os.environ["ODOO_DB"], os.environ["ODOO_USER"],
            os.environ["ODOO_PASSWORD"], {}
        )
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        domain = [
            ["active", "=", active],
            ["type", "=", product_type],
            ["is_storable", "=", False],
        ]
        count = models.execute_kw(
            os.environ["ODOO_DB"], uid, os.environ["ODOO_PASSWORD"],
            "product.template", "search_count", [domain]
        )
        if not isinstance(count, int):
            fail("Odoo returned a non-integer count")
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: %s" % exc)
    print(json.dumps({"result": count}, separators=(",", ":")))


if __name__ == "__main__":
    main()
