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
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    operation = params.get("operation", "total_on_hand")
    location_usage = params.get("location_usage", "internal")
    product_type = params.get("product_type", "product")
    if operation != "total_on_hand":
        fail("unsupported operation")
    if location_usage != "internal" or product_type != "product":
        fail("only internal locations and storable (product) products are supported")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))

    url = os.environ["ODOO_URL"].rstrip("/")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"],
                              os.environ["ODOO_PASSWORD"], {})
    if not uid:
        fail("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    db, password = os.environ["ODOO_DB"], os.environ["ODOO_PASSWORD"]

    def call(model, method, args, kwargs=None):
        return models.execute_kw(db, uid, password, model, method, args, kwargs or {})

    location_ids = call("stock.location", "search", [[("usage", "=", location_usage)]])
    product_ids = call("product.product", "search", [[("product_tmpl_id.type", "=", product_type)]])
    if not location_ids or not product_ids:
        total = 0.0
    else:
        groups = call("stock.quant", "read_group", [[
            ("location_id", "in", location_ids),
            ("product_id", "in", product_ids),
        ], ["quantity"], []])
        total = sum(float(group.get("quantity", 0.0) or 0.0) for group in groups)
    print(json.dumps({"result": total}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(str(exc))
