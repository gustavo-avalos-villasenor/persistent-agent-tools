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
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
            raise ValueError("quantity must be a number")
    except Exception as exc:
        fail("invalid parameters: " + str(exc))

    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    url = os.environ["ODOO_URL"].rstrip("/")
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        db, password = os.environ["ODOO_DB"], os.environ["ODOO_PASSWORD"]

        def call(model, method, args=None, kwargs=None):
            return models.execute_kw(db, uid, password, model, method, args or [], kwargs or {})

        existing = call("product.template", "search", [[("name", "=", name)]], {"limit": 1})
        if existing:
            product_id = existing[0]
            product = call("product.template", "read", [product_id], {"fields": ["type", "is_storable"]})[0]
            if product["type"] != "consu" or not product["is_storable"]:
                fail("an existing product with this name is not storable")
        else:
            product_id = call("product.template", "create", [{"name": name, "type": "consu", "is_storable": True}])
        variant_id = call("product.template", "read", [product_id], {"fields": ["product_variant_id"]})[0]["product_variant_id"][0]
        locations = call("stock.location", "search", [[("complete_name", "=", "WH/Stock")]], {"limit": 2})
        if len(locations) != 1:
            fail("could not uniquely identify WH/Stock")
        location_id = locations[0]
        quants = call("stock.quant", "search", [[("product_id", "=", variant_id), ("location_id", "=", location_id)]], {"limit": 1})
        context = {"inventory_mode": True, "active_model": "stock.quant"}
        if quants:
            quant_id = quants[0]
        else:
            quant_id = call("stock.quant", "create", [{"product_id": variant_id, "location_id": location_id, "inventory_quantity": quantity}], {"context": context})
        call("stock.quant", "write", [[quant_id], {"inventory_quantity": quantity}], {"context": context})
        try:
            call("stock.quant", "action_apply_inventory", [[quant_id]], {"context": context})
        except xmlrpc.client.Fault as exc:
            if "cannot marshal None" not in str(exc):
                raise
        applied = call("stock.quant", "read", [quant_id], {"fields": ["quantity"]})[0]["quantity"]
        if abs(applied - quantity) > 1e-9:
            fail("inventory quantity verification failed")
        print(json.dumps({"result": product_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
