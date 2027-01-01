#!/usr/bin/env python3
"""Create a storable Odoo product and set its on-hand quantity in WH/Stock."""
import json
import os
import sys
import xmlrpc.client


class OdooError(RuntimeError):
    pass


def call(models, db, uid, password, model, method, args, kwargs=None):
    try:
        return models.execute_kw(db, uid, password, model, method, args, kwargs or {})
    except Exception as exc:
        raise OdooError(f"Odoo {model}.{method} failed: {exc}") from exc


def main():
    if len(sys.argv) != 2:
        raise ValueError("usage: python3 tool.py '<json params>'")
    try:
        params = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON parameters: {exc}") from exc
    if not isinstance(params, dict) or set(params) != {"name", "quantity"}:
        raise ValueError("params must contain exactly name and quantity")
    name, quantity = params["name"], params["quantity"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")
    if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
        raise ValueError("quantity must be a number")

    url, db, username, password = (os.environ.get(k) for k in
                                     ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"))
    if not all((url, db, username, password)):
        raise OdooError("ODOO_URL, ODOO_DB, ODOO_USER, and ODOO_PASSWORD must be set")
    common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common", allow_none=True)
    try:
        uid = common.authenticate(db, username, password, {})
    except Exception as exc:
        raise OdooError(f"Odoo authentication failed: {exc}") from exc
    if not uid:
        raise OdooError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object", allow_none=True)

    # Reuse a uniquely named storable product so a retry after a transport error
    # does not create a duplicate. Ambiguous matches are rejected.
    existing = call(models, db, uid, password, "product.template", "search_read",
                    [[("name", "=", name)]],
                    {"fields": ["id", "name", "is_storable"], "limit": 2})
    if len(existing) > 1:
        raise OdooError(f"multiple product templates are named {name!r}")
    if existing:
        if not existing[0]["is_storable"]:
            raise OdooError(f"product {name!r} exists but is not storable")
        product_id = existing[0]["id"]
    else:
        product_id = call(models, db, uid, password, "product.template", "create",
                          [{"name": name, "is_storable": True}])

    locations = call(models, db, uid, password, "stock.location", "search_read",
                     [[("complete_name", "=", "WH/Stock"), ("usage", "=", "internal")]],
                     {"fields": ["id", "complete_name", "usage"], "limit": 2})
    if len(locations) != 1:
        raise OdooError(f"expected one internal location named WH/Stock; found {len(locations)}")
    location_id = locations[0]["id"]

    products = call(models, db, uid, password, "product.product", "search_read",
                    [[("product_tmpl_id", "=", product_id)]],
                    {"fields": ["id", "product_tmpl_id"], "limit": 2})
    if len(products) != 1:
        raise OdooError(f"expected one variant for product template {product_id}; found {len(products)}")
    product_id_variant = products[0]["id"]

    quants = call(models, db, uid, password, "stock.quant", "search_read",
                  [[("product_id", "=", product_id_variant), ("location_id", "=", location_id)]],
                  {"fields": ["id", "quantity", "inventory_quantity"], "limit": 2})
    if len(quants) > 1:
        raise OdooError("multiple stock quants found for this product and location")
    if quants:
        quant_id = quants[0]["id"]
        call(models, db, uid, password, "stock.quant", "write",
             [[quant_id], {"inventory_quantity": quantity}])
    else:
        quant_id = call(models, db, uid, password, "stock.quant", "create",
                        [{"product_id": product_id_variant, "location_id": location_id,
                          "inventory_quantity": quantity}])
    try:
        call(models, db, uid, password, "stock.quant", "action_apply_inventory", [[quant_id]])
    except OdooError as exc:
        # Some Odoo XML-RPC deployments apply the method but cannot serialize
        # its None return value. Confirm the persisted on-hand value before
        # treating that specific response failure as successful.
        if "cannot marshal None" not in str(exc):
            raise
        persisted = call(models, db, uid, password, "stock.quant", "read", [[quant_id]],
                         {"fields": ["quantity"]})
        if len(persisted) != 1 or float(persisted[0]["quantity"]) != float(quantity):
            raise OdooError("inventory action response failed and requested quantity was not persisted") from exc
    print(json.dumps({"result": product_id}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
