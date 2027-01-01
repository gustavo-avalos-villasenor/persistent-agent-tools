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
        location_name = params.get("location_name", "WH/Stock")
        if not isinstance(name, str) or not name:
            raise ValueError("name must be a non-empty string")
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or quantity < 0:
            raise ValueError("quantity must be a non-negative number")
        if not isinstance(location_name, str) or not location_name:
            raise ValueError("location_name must be a non-empty string")
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        fail("invalid parameters: " + str(exc))

    url, db, user, password = (os.environ.get(k) for k in
                               ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"))
    if not all((url, db, user, password)):
        fail("ODOO_URL, ODOO_DB, ODOO_USER and ODOO_PASSWORD are required")
    try:
        common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            fail("Odoo authentication failed")
        api = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object", allow_none=True)
        kw = {"fields": ["id"], "limit": 1}
        locations = api.execute_kw(db, uid, password, "stock.location", "search_read",
                                   [[("complete_name", "=", location_name), ("usage", "=", "internal")]], kw)
        if not locations:
            fail("stock location not found: " + location_name)
        location_id = locations[0]["id"]
        existing = api.execute_kw(db, uid, password, "product.template", "search",
                                  [[("name", "=", name), ("is_storable", "=", True)]], {"limit": 1})
        template_id = existing[0] if existing else api.execute_kw(
            db, uid, password, "product.template", "create",
            [{"name": name, "type": "consu", "is_storable": True}])
        variants = api.execute_kw(db, uid, password, "product.template", "read",
                                  [[template_id]], {"fields": ["product_variant_id"]})
        product_id = variants[0]["product_variant_id"][0]
        quants = api.execute_kw(db, uid, password, "stock.quant", "search",
                                [[("product_id", "=", product_id), ("location_id", "=", location_id)]],
                                {"limit": 1})
        if quants:
            api.execute_kw(db, uid, password, "stock.quant", "write",
                           [quants, {"inventory_quantity": quantity}])
            quant_id = quants[0]
        else:
            quant_id = api.execute_kw(db, uid, password, "stock.quant", "create",
                                      [{"product_id": product_id, "location_id": location_id,
                                        "inventory_quantity": quantity}])
        try:
            api.execute_kw(db, uid, password, "stock.quant", "action_apply_inventory", [[quant_id]])
        except xmlrpc.client.Fault:
            # Some Odoo deployments apply the adjustment but return Python None,
            # which their XML-RPC endpoint cannot serialize. Verify the mutation.
            check = api.execute_kw(db, uid, password, "stock.quant", "read",
                                   [[quant_id]], {"fields": ["quantity"]})
            if not check or check[0]["quantity"] != quantity:
                raise
        print(json.dumps({"result": template_id}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
