#!/usr/bin/env python3
"""Create an Odoo storable product and set its quantity in WH/Stock."""
import os
import sys
import xmlrpc.client


def main():
    base = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    password = os.environ["ODOO_PASSWORD"]
    uid = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/common").authenticate(
        db, os.environ["ODOO_USER"], password, {}
    )
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    api = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/object")

    def call(model, method, args=None, kwargs=None):
        return api.execute_kw(db, uid, password, model, method, args or [], kwargs or {})

    name = sys.argv[1] if len(sys.argv) > 1 else "pilot11241113 spare part 0 S"
    target_quantity = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
    ids = call("product.template", "search", [[("name", "=", name)]], {"limit": 1})
    template_fields = call("product.template", "fields_get", [],
                           {"attributes": ["type", "selection"]})
    modern_product_schema = "product" not in [x[0] for x in template_fields["type"]["selection"]]
    if ids:
        template_id = ids[0]
        product = call("product.template", "read", [[template_id]],
                       {"fields": (["type", "is_storable"] if modern_product_schema else ["type"])
                        + ["product_variant_id"]})[0]
        if (modern_product_schema and
                (product["type"] != "consu" or not product["is_storable"])) or \
           (not modern_product_schema and product["type"] != "product"):
            raise RuntimeError("Existing product is not storable")
    else:
        values = {"name": name}
        if modern_product_schema:
            values.update({"type": "consu", "is_storable": True})
        else:
            values["type"] = "product"
        template_id = call("product.template", "create", [values])
        product = call("product.template", "read", [[template_id]],
                       {"fields": ["product_variant_id"]})[0]
    variant_id = product["product_variant_id"][0]
    location_id = call("stock.location", "search",
                       [[("complete_name", "=", "WH/Stock")]], {"limit": 1})[0]
    quant_ids = call("stock.quant", "search",
                     [[("product_id", "=", variant_id), ("location_id", "=", location_id)]],
                     {"limit": 1})
    if quant_ids:
        quant_id = quant_ids[0]
        call("stock.quant", "write", [[quant_id], {"inventory_quantity": target_quantity}])
    else:
        quant_id = call("stock.quant", "create", [{
            "product_id": variant_id, "location_id": location_id,
            "inventory_quantity": target_quantity,
        }])
    try:
        call("stock.quant", "action_apply_inventory", [[quant_id]])
    except xmlrpc.client.Fault as exc:
        # Odoo 17 may apply the change but return XML-RPC-incompatible None.
        if "cannot marshal None" not in str(exc):
            raise
    result_fields = ["id", "name", "type", "qty_available"]
    if modern_product_schema:
        result_fields.append("is_storable")
    result = call("product.template", "read", [[template_id]], {"fields": result_fields})[0]
    storable = ((result["type"] == "consu" and result["is_storable"]) if modern_product_schema
                else result["type"] == "product")
    if not storable or result["qty_available"] != target_quantity:
        raise RuntimeError("Verification failed: %r" % result)
    print(result)


if __name__ == "__main__":
    main()
