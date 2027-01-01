#!/usr/bin/env python3
"""Report total quantity in internal locations for storable products."""

import json
import os
import sys
import xmlrpc.client


def required_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError("missing environment variable " + name)
    return value


def main():
    if len(sys.argv) != 2:
        raise RuntimeError("expected one JSON params argument")
    try:
        params = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        raise RuntimeError("params must be valid JSON") from exc
    if params != {}:
        raise RuntimeError("params must be an empty object")

    url = required_env("ODOO_URL").rstrip("/")
    db = required_env("ODOO_DB")
    user = required_env("ODOO_USER")
    password = required_env("ODOO_PASSWORD")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    domain = [
        ["product_id.product_tmpl_id.is_storable", "=", True],
        ["location_id.usage", "=", "internal"],
    ]
    groups = models.execute_kw(
        db, uid, password, "stock.quant", "read_group",
        [domain], {"fields": ["quantity"], "groupby": []},
    )
    total = groups[0].get("quantity", 0.0) if groups else 0.0
    print(json.dumps({"result": float(total)}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
