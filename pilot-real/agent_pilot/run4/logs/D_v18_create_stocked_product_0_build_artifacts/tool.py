#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def fail(message):
    raise RuntimeError(message)


def main(params):
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    name = params.get("name")
    quantity = params.get("quantity")
    location_path = params.get("location_path", "WH/Stock")
    requested_template_id = params.get("template_id")
    if not isinstance(name, str) or not name.strip():
        fail("name must be a non-empty string")
    if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or quantity < 0:
        fail("quantity must be a non-negative number")
    if not isinstance(location_path, str) or not location_path.strip():
        fail("location_path must be a non-empty string")
    if requested_template_id is not None and (isinstance(requested_template_id, bool) or not isinstance(requested_template_id, int) or requested_template_id <= 0):
        fail("template_id must be a positive integer")

    required = ["ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    url = os.environ["ODOO_URL"].rstrip("/")
    db, user, password = (os.environ[k] for k in required[1:])
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        fail("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)

    def call(model, method, args=None, kwargs=None):
        try:
            return models.execute_kw(db, uid, password, model, method, args or [], kwargs or {})
        except xmlrpc.client.Fault as exc:
            # Odoo applies this action but some deployments fail serializing its
            # Python None return value over XML-RPC.
            if method == "action_apply_inventory" and "cannot marshal None" in str(exc):
                return None
            raise

    locations = call("stock.location", "search", [[[
        "complete_name", "=", location_path
    ]]], {"limit": 2})
    if len(locations) != 1:
        fail("expected exactly one stock location named " + location_path)
    location_id = locations[0]

    if requested_template_id is not None:
        template_id = requested_template_id
    else:
        existing = call("product.template", "search", [[[
            "name", "=", name
        ]]], {"limit": 2})
        if len(existing) > 1:
            fail("multiple products already have this exact name; pass template_id to recover safely")
        template_id = existing[0] if existing else call("product.template", "create", [{
        "name": name,
        "type": "consu",
        "is_storable": True,
        }])
    try:
        products = call("product.product", "search", [[[
            "product_tmpl_id", "=", template_id
        ]]], {"limit": 1})
        if len(products) != 1:
            fail("created product variant could not be found")
        product_id = products[0]
        quant_ids = call("stock.quant", "search", [[
            ["product_id", "=", product_id],
            ["location_id", "=", location_id],
            ["lot_id", "=", False],
            ["package_id", "=", False],
            ["owner_id", "=", False],
        ]], {"limit": 1})
        if quant_ids:
            quant_id = quant_ids[0]
            call("stock.quant", "write", [[quant_id], {"inventory_quantity": quantity}])
        else:
            quant_id = call("stock.quant", "create", [{
                "product_id": product_id,
                "location_id": location_id,
                "inventory_quantity": quantity,
            }])
        call("stock.quant", "action_apply_inventory", [[quant_id]])
    except Exception:
        # The product is intentionally left intact if the inventory adjustment fails;
        # the caller receives a non-zero error and can investigate without ambiguity.
        raise
    return template_id


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            fail("usage: python3 tool.py '<json params>'")
        result = main(json.loads(sys.argv[1]))
        print(json.dumps({"result": result}, separators=(",", ":")))
    except Exception as exc:
        print("error: " + str(exc), file=sys.stderr)
        sys.exit(1)
