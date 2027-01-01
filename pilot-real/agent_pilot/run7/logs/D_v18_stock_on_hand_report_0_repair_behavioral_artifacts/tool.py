#!/usr/bin/env python3
"""Report stock on hand through Odoo's XML-RPC API."""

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
        if not isinstance(params, dict):
            raise ValueError("parameters must be a JSON object")
        product_type = params.get("product_type", "product")
        location_usage = params.get("location_usage", "internal")
        if not isinstance(product_type, str) or not isinstance(location_usage, str):
            raise ValueError("product_type and location_usage must be strings")

        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]

        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(db, user, password, {})
        if not uid:
            raise RuntimeError("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        # Odoo 18 replaced the old ``type=product`` storable value with the
        # computed ``is_storable`` flag. Keep the existing parameter value
        # and invocation contract, translating its default meaning to the
        # new field; other explicitly requested Odoo type values remain
        # supported.
        product_filter = (
            ("product_id.is_storable", "=", True)
            if product_type == "product"
            else ("product_id.type", "=", product_type)
        )
        domain = [product_filter, ("location_id.usage", "=", location_usage)]
        grouped = models.execute_kw(
            db, uid, password, "stock.quant", "read_group",
            [domain], {"fields": ["quantity:sum"], "groupby": []},
        )
        total = float(grouped[0].get("quantity", 0.0)) if grouped else 0.0
        print(json.dumps({"result": total}, separators=(",", ":")))
    except (KeyError, ValueError, TypeError, xmlrpc.client.Fault,
            xmlrpc.client.ProtocolError, OSError, RuntimeError) as exc:
        fail("error: " + str(exc))


if __name__ == "__main__":
    main()
