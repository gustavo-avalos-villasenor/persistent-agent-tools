#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def fail(message):
    raise RuntimeError(message)


def main():
    if len(sys.argv) != 2:
        fail("expected one JSON parameter argument")
    try:
        params = json.loads(sys.argv[1])
    except Exception as exc:
        fail("invalid JSON parameters: %s" % exc)
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    name = params.get("name")
    quantity = params.get("quantity")
    location_name = params.get("location", "WH/Stock")
    tracking = params.get("tracking", "none")
    if not isinstance(name, str) or not name.strip():
        fail("name must be a non-empty string")
    if not isinstance(quantity, (int, float)) or isinstance(quantity, bool) or quantity < 0:
        fail("quantity must be a non-negative number")
    if not isinstance(location_name, str) or not location_name:
        fail("location must be a non-empty string")
    if tracking not in ("none", "lot", "serial"):
        fail("tracking must be one of none, lot, serial")

    url, db, user, password = (os.environ.get(k) for k in
                               ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"))
    if not all((url, db, user, password)):
        fail("ODOO_URL, ODOO_DB, ODOO_USER and ODOO_PASSWORD are required")
    common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})
    if not uid:
        fail("Odoo authentication failed")
    api = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object")
    call = lambda model, method, args, kw=None: api.execute_kw(db, uid, password, model, method, args, kw or {})

    cats = call("product.category", "search", [[("name", "=", "All")]], {"limit": 1})
    if not cats:
        cats = call("product.category", "search", [[]], {"limit": 1, "order": "id"})
    if not cats:
        fail("no product category is available")
    uoms = call("uom.uom", "search", [[("name", "=", "Units")]], {"limit": 1})
    if not uoms:
        fail("the Units unit of measure is unavailable")
    existing = call("product.template", "search", [[("name", "=", name)]], {"limit": 1, "order": "id"})
    if existing:
        template_id = existing[0]
    else:
        template_id = call("product.template", "create", [{
            "name": name, "detailed_type": "product", "type": "product",
            "tracking": tracking, "categ_id": cats[0], "uom_id": uoms[0], "uom_po_id": uoms[0]
        }])
    variants = call("product.product", "search", [[("product_tmpl_id", "=", template_id)]], {"limit": 1})
    if not variants:
        fail("created product has no variant")
    locations = call("stock.location", "search", [[("complete_name", "=", location_name), ("usage", "=", "internal")]], {"limit": 1})
    if not locations:
        fail("internal location not found: %s" % location_name)
    loc = locations[0]
    quants = call("stock.quant", "search", [[("product_id", "=", variants[0]), ("location_id", "=", loc)]], {"limit": 1})
    if quants:
        quant = quants[0]
        call("stock.quant", "write", [quants, {"quantity": quantity}])
    else:
        quant = call("stock.quant", "create", [{"product_id": variants[0], "location_id": loc, "quantity": quantity}])
    print(json.dumps({"result": template_id}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("error: %s" % exc, file=sys.stderr)
        sys.exit(1)
