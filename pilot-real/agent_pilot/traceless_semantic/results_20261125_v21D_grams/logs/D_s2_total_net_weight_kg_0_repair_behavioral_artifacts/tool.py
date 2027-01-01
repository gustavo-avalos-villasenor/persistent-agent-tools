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
        fail("expected one JSON parameter argument")
    try:
        params = json.loads(sys.argv[1])
    except Exception as exc:
        fail("invalid JSON parameters: %s" % exc)
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    category = params.get("category")
    if not isinstance(category, str) or not category.strip():
        fail("category must be a non-empty string")
    decimals = params.get("decimals", 3)
    if not isinstance(decimals, int) or isinstance(decimals, bool) or decimals < 0:
        fail("decimals must be a non-negative integer")
    try:
        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        category_ids = models.execute_kw(
            db, uid, password, "product.category", "search",
            [[("name", "=", category.strip())]], {"limit": 2})
        if len(category_ids) != 1:
            fail("expected exactly one product category named %r" % category)
        products = models.execute_kw(
            db, uid, password, "product.template", "search_read",
            [[("active", "=", True), ("categ_id", "=", category_ids[0])]],
            {"fields": ["x_net_weight"]})
        # Odoo stores this custom Net Weight field in grams; the public
        # interface of this tool reports kilograms.
        total = sum(float(product.get("x_net_weight") or 0.0) for product in products) / 1000.0
        result = round(total, decimals)
        print(json.dumps({"result": result}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("%s: %s" % (type(exc).__name__, exc))


if __name__ == "__main__":
    main()
