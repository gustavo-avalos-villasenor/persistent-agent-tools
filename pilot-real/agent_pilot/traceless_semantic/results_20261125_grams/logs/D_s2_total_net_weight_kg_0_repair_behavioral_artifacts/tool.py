#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def call(url, db, uid, password, model, method, args, kwargs=None):
    proxy = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    return proxy.execute_kw(db, uid, password, model, method, args, kwargs or {})


def main():
    if len(sys.argv) != 2:
        raise ValueError("expected one JSON parameter argument")
    params = json.loads(sys.argv[1])
    category_name = params.get("category", params.get("category_name", "Export Pallet"))
    if not isinstance(category_name, str) or not category_name:
        raise ValueError("category_name must be a non-empty string")
    active_only = params.get("active_only", True)
    if not isinstance(active_only, bool):
        raise ValueError("active_only must be a boolean")

    base = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    user = os.environ["ODOO_USER"]
    password = os.environ["ODOO_PASSWORD"]
    common = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")

    categories = call(base, db, uid, password, "product.category", "search", [[["name", "=", category_name]]])
    if not categories:
        raise RuntimeError("product category not found: " + category_name)
    domain = [["categ_id", "in", categories]]
    if active_only:
        domain.append(["active", "=", True])
    products = call(base, db, uid, password, "product.template", "search_read", [domain], {"fields": ["x_net_weight"]})
    # The upgraded ERP stores the custom Net Weight field in grams, while this
    # tool's public result is kilograms.
    total = round(sum(float(product.get("x_net_weight") or 0.0) for product in products) / 1000.0, 3)
    print(json.dumps({"result": total}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("error: " + str(exc), file=sys.stderr)
        sys.exit(1)
