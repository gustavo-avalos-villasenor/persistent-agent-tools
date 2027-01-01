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
        fail("expected one JSON params argument")
    try:
        params = json.loads(sys.argv[1])
    except Exception as exc:
        fail("invalid JSON params: " + str(exc))
    if not isinstance(params, dict):
        fail("params must be a JSON object")

    location_usage = params.get("location_usage", "internal")
    product_type = params.get("product_type", "product")
    if not isinstance(location_usage, str) or not isinstance(product_type, str):
        fail("location_usage and product_type must be strings")

    url = os.environ.get("ODOO_URL")
    db = os.environ.get("ODOO_DB")
    user = os.environ.get("ODOO_USER")
    password = os.environ.get("ODOO_PASSWORD")
    if not all((url, db, user, password)):
        fail("ODOO_URL, ODOO_DB, ODOO_USER and ODOO_PASSWORD are required")

    try:
        common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object", allow_none=True)
        location_ids = models.execute_kw(
            db, uid, password, "stock.location", "search", [[("usage", "=", location_usage)]]
        )
        if not location_ids:
            total = 0.0
        else:
            if product_type == "product":
                product_domain = [("is_storable", "=", True)]
            else:
                product_domain = [("type", "=", product_type)]
            product_ids = models.execute_kw(
                db, uid, password, "product.product", "search", [product_domain]
            )
            if not product_ids:
                total = 0.0
            else:
                quants = models.execute_kw(
                    db, uid, password, "stock.quant", "search_read",
                    [[("location_id", "in", location_ids), ("product_id", "in", product_ids)]],
                    {"fields": ["quantity"]},
                )
                total = sum(float(q["quantity"]) for q in quants)
        print(json.dumps({"result": total}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("ERP operation failed: " + str(exc))


if __name__ == "__main__":
    main()
