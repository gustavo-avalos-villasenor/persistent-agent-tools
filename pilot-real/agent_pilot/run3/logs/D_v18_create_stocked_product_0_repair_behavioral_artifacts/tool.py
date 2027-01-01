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
        fail("usage: python3 tool.py '<json params>'")
    try:
        params = json.loads(sys.argv[1])
        name = params["name"]
        quantity = params["quantity"]
        if not isinstance(name, str) or not name:
            raise ValueError("name must be a non-empty string")
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or quantity < 0:
            raise ValueError("quantity must be a non-negative number")
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        fail("invalid params: " + str(exc))

    url, db, user, password = (os.environ.get(k) for k in (
        "ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"))
    if not all((url, db, user, password)):
        fail("missing ODOO_URL, ODOO_DB, ODOO_USER, or ODOO_PASSWORD")
    try:
        common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common")
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object")
        call = lambda model, method, args, kwargs=None: models.execute_kw(
            db, uid, password, model, method, args, kwargs or {})

        existing = call("product.template", "search", [[("name", "=", name)]], {"limit": 1})
        template_id = existing[0] if existing else call(
            "product.template", "create", [{
                "name": name,
                "type": "consu",
                "is_storable": True,
            }])
        variants = call("product.product", "search", [[("product_tmpl_id", "=", template_id)]], {"limit": 1})
        if not variants:
            raise RuntimeError("created product has no variant")
        locations = call("stock.location", "search", [[("complete_name", "=", "WH/Stock")]], {"limit": 1})
        if not locations:
            raise RuntimeError("WH/Stock location not found")
        found_quants = call("stock.quant", "search", [[
            ("product_id", "=", variants[0]), ("location_id", "=", locations[0])
        ]], {"limit": 1})
        if found_quants:
            quant_id = found_quants[0]
            call("stock.quant", "write", [[quant_id], {"inventory_quantity": quantity}])
        else:
            quant_id = call("stock.quant", "create", [{
                "product_id": variants[0], "location_id": locations[0],
                "inventory_quantity": quantity,
            }])
        try:
            call("stock.quant", "action_apply_inventory", [[quant_id]])
        except xmlrpc.client.Fault as exc:
            if "cannot marshal None" not in str(exc):
                raise
        print(json.dumps({"result": template_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
