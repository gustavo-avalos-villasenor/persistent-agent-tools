#!/usr/bin/env python3
"""Report stock quantities from Odoo using only the Python standard library."""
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
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    # Odoo 18 renamed the storable product type selection from ``product``
    # to ``consu`` (Goods). Keep the parameter name for invocation
    # compatibility, but use the current selection as the default.
    product_types = params.get("product_types", ["consu"])
    location_usages = params.get("location_usages", ["internal"])
    if (not isinstance(product_types, list) or
            not all(isinstance(x, str) for x in product_types) or
            not isinstance(location_usages, list) or
            not all(isinstance(x, str) for x in location_usages)):
        fail("product_types and location_usages must be arrays of strings")

    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    url = os.environ["ODOO_URL"].rstrip("/")
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"],
                                  os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        db = os.environ["ODOO_DB"]
        password = os.environ["ODOO_PASSWORD"]
        product_ids = models.execute_kw(db, uid, password, "product.product", "search",
                                        [[("type", "in", product_types)]])
        location_ids = models.execute_kw(db, uid, password, "stock.location", "search",
                                         [[("usage", "in", location_usages)]])
        if not product_ids or not location_ids:
            total = 0.0
        else:
            quants = models.execute_kw(
                db, uid, password, "stock.quant", "search_read",
                [[("product_id", "in", product_ids),
                  ("location_id", "in", location_ids)]],
                {"fields": ["quantity"]})
            total = sum(float(row.get("quantity", 0.0) or 0.0) for row in quants)
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: " + str(exc))
    print(json.dumps({"result": total}, separators=(",", ":")))


if __name__ == "__main__":
    main()
