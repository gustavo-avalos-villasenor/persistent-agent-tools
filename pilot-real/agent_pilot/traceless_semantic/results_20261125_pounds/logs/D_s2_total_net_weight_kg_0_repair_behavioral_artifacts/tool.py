#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


POUNDS_PER_KILOGRAM = 2.20462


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
        category_name = params.get("category", params.get("category_name"))
        if not isinstance(category_name, str) or not category_name:
            raise ValueError("category_name must be a non-empty string")
        active_only = params.get("active_only", True)
        if not isinstance(active_only, bool):
            raise ValueError("active_only must be boolean")
        decimals = params.get("decimals", 3)
        if isinstance(decimals, bool) or not isinstance(decimals, int) or decimals < 0:
            raise ValueError("decimals must be a non-negative integer")
    except (json.JSONDecodeError, ValueError) as exc:
        fail("invalid parameters: " + str(exc))

    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        db, password = os.environ["ODOO_DB"], os.environ["ODOO_PASSWORD"]
        categories = models.execute_kw(db, uid, password, "product.category", "search", [[("name", "=", category_name)]], {"limit": 1})
        if not categories:
            fail("product category not found: " + category_name)
        domain = [("categ_id", "=", categories[0])]
        if active_only:
            domain.append(("active", "=", True))
        products = models.execute_kw(db, uid, password, "product.template", "search_read", [domain], {"fields": ["x_net_weight"]})
        total = round(sum(float(product.get("x_net_weight") or 0.0) for product in products) / POUNDS_PER_KILOGRAM, decimals)
        print(json.dumps({"result": total}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
