#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation


POUND_TO_KG = Decimal("0.45359237")


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        fail("expected one JSON argument")
    try:
        params = json.loads(sys.argv[1])
    except Exception as exc:
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")
    category_name = params.get("category")
    if not isinstance(category_name, str) or not category_name:
        fail("category must be a non-empty string")
    active_only = params.get("active_only", True)
    if not isinstance(active_only, bool):
        fail("active_only must be boolean")
    precision = params.get("precision", 3)
    if not isinstance(precision, int) or isinstance(precision, bool) or precision < 0 or precision > 6:
        fail("precision must be an integer from 0 to 6")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variables: " + ", ".join(missing))
    url = os.environ["ODOO_URL"].rstrip("/")
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {})
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        db, user, password = os.environ["ODOO_DB"], uid, os.environ["ODOO_PASSWORD"]
        categories = models.execute_kw(db, user, password, "product.category", "search", [[("name", "=", category_name)]], {"order": "id"})
        if not categories:
            fail("product category not found: " + category_name)
        domain = [("categ_id", "in", categories)]
        if active_only:
            domain.append(("active", "=", True))
        products = models.execute_kw(db, user, password, "product.template", "search_read", [domain], {"fields": ["x_net_weight"], "order": "id"})
        total = Decimal("0")
        for product in products:
            try:
                total += Decimal(str(product.get("x_net_weight") or 0)) * POUND_TO_KG
            except (InvalidOperation, ValueError) as exc:
                fail("invalid net weight returned by Odoo: " + str(exc))
        quantum = Decimal(1).scaleb(-precision)
        rounded = total.quantize(quantum, rounding=ROUND_HALF_UP)
        result = float(rounded)
        print(json.dumps({"result": result}, separators=(",", ":")))
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo operation failed: " + str(exc))


if __name__ == "__main__":
    main()
