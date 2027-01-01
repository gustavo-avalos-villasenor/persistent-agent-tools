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
        # Keep the documented object form, while also accepting a JSON string
        # from older runners that serialized the sole argument directly.
        if isinstance(params, str):
            # Older runners serialize the sole string argument directly.
            category_name = params
            options = {}
        elif isinstance(params, list) and len(params) == 1:
            # Some runners wrap a single declared argument in a JSON array.
            category_name = params[0]
            options = {}
        elif isinstance(params, dict):
            # The documented form is an object. Keep its options intact while
            # resolving the legacy category alias only when needed.
            options = params
            category_name = params.get("category_name")
            if not isinstance(category_name, str) or not category_name.strip():
                category_name = params.get("category")
        else:
            raise ValueError("parameters must be a JSON object")
        if not isinstance(category_name, str) or not category_name.strip():
            raise ValueError("category_name must be a non-empty string")
        category_name = category_name.strip()
        include_children = options.get("include_child_categories", False)
        if not isinstance(include_children, bool):
            raise ValueError("include_child_categories must be boolean")

        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            raise RuntimeError("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)

        categories = models.execute_kw(
            db, uid, password, "product.category", "search_read",
            [[("name", "=", category_name)]],
            {"fields": ["id", "name"], "limit": 2},
        )
        if len(categories) != 1:
            raise RuntimeError("expected exactly one matching product category")
        category_id = categories[0]["id"]
        domain = [("active", "=", True)]
        if include_children:
            domain.append(("categ_id", "child_of", category_id))
        else:
            domain.append(("categ_id", "=", category_id))
        products = models.execute_kw(
            db, uid, password, "product.template", "search_read",
            [domain], {"fields": ["active", "categ_id", "x_net_weight"]},
        )
        # Odoo stores this custom field in grams; the tool's public result is kg.
        total = sum(float(product.get("x_net_weight") or 0.0) / 1000.0 for product in products)
        print(json.dumps({"result": round(total, 3)}, separators=(",", ":")))
    except (KeyError, ValueError, TypeError, RuntimeError, OSError,
            xmlrpc.client.Fault, xmlrpc.client.ProtocolError) as exc:
        fail(str(exc))


if __name__ == "__main__":
    main()
