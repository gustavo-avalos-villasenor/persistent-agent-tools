#!/usr/bin/env python3
"""Create a storable Odoo product and set inventory at a stock location."""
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
    except Exception as exc:
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    name = params.get("name")
    quantity = params.get("quantity")
    location_name = params.get("location", "WH/Stock")
    if not isinstance(name, str) or not name.strip():
        fail("name must be a non-empty string")
    if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
        fail("quantity must be a number")
    if quantity < 0:
        fail("quantity must be non-negative")
    if not isinstance(location_name, str) or not location_name:
        fail("location must be a non-empty string")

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
        api = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object", allow_none=True)
        execute = lambda model, method, args, kwargs=None: api.execute_kw(
            db, uid, password, model, method, args, kwargs or {}
        )

        locations = execute("stock.location", "search_read", [[
            ["complete_name", "=", location_name], ["usage", "=", "internal"]
        ]], {"fields": ["id"], "limit": 2})
        if len(locations) != 1:
            fail("expected exactly one internal location named " + location_name)
        location_id = locations[0]["id"]

        existing = execute("product.template", "search", [[
            ["name", "=", name.strip()]
        ]], {"limit": 2})
        if len(existing) > 1:
            fail("multiple product templates already have this exact name")
        template_id = existing[0] if existing else execute("product.template", "create", [{
            "name": name.strip(), "is_storable": True
        }])
        if existing:
            execute("product.template", "write", [[template_id], {"is_storable": True}])
        variants = execute("product.product", "search_read", [[
            ["product_tmpl_id", "=", template_id]
        ]], {"fields": ["id"], "limit": 2})
        if len(variants) != 1:
            fail("created product template did not yield exactly one variant")
        product_id = variants[0]["id"]

        quants = execute("stock.quant", "search", [[
            ["product_id", "=", product_id], ["location_id", "=", location_id]
        ]], {"limit": 2})
        if len(quants) > 1:
            fail("multiple quants found for the new product and location")
        quant_id = quants[0] if quants else execute("stock.quant", "create", [{
            "product_id": product_id, "location_id": location_id,
            "inventory_quantity": quantity
        }])
        if quants:
            execute("stock.quant", "write", [[quant_id], {"inventory_quantity": quantity}])
        try:
            execute("stock.quant", "action_apply_inventory", [[quant_id]])
        except Exception:
            # Some Odoo XML-RPC deployments apply the action but fail to
            # marshal its empty return value. Verification below distinguishes
            # that case from a real operation failure.
            pass
        result_quant = execute("stock.quant", "search_read", [[
            ["id", "=", quant_id]
        ]], {"fields": ["quantity"], "limit": 1})
        if not result_quant or abs(result_quant[0]["quantity"] - quantity) > 1e-9:
            fail("inventory quantity was not set as requested")
        print(json.dumps({"result": template_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
