#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"missing environment variable {name}")
    return value


def main():
    if len(sys.argv) != 2:
        raise ValueError("expected exactly one JSON params argument")
    params = json.loads(sys.argv[1])
    if params != {}:
        raise ValueError("params must be an empty object")

    url = required_env("ODOO_URL").rstrip("/")
    db = required_env("ODOO_DB")
    user = required_env("ODOO_USER")
    password = required_env("ODOO_PASSWORD")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)

    def call(model, method, args, kwargs=None):
        return models.execute_kw(db, uid, password, model, method, args, kwargs or {})

    locations = call("stock.location", "search", [[("usage", "=", "internal")]])
    products = call("product.product", "search", [[("is_storable", "=", True)]])
    if not locations or not products:
        total = 0.0
    else:
        quants = call(
            "stock.quant",
            "search_read",
            [[("location_id", "in", locations), ("product_id", "in", products)]],
            {"fields": ["quantity"]},
        )
        total = sum(float(quant["quantity"]) for quant in quants)
    print(json.dumps({"result": total}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
