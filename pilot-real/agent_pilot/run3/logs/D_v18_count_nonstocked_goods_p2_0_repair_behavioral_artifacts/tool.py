#!/usr/bin/env python3
import json
import os
import sys
import xmlrpc.client


def main():
    if len(sys.argv) != 2:
        raise ValueError("expected one JSON params argument")
    params = json.loads(sys.argv[1])
    if params != {}:
        raise ValueError("params must be an empty object")
    url = os.environ["ODOO_URL"].rstrip("/")
    db = os.environ["ODOO_DB"]
    user = os.environ["ODOO_USER"]
    password = os.environ["ODOO_PASSWORD"]
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    domain = [
        ["active", "=", True],
        ["type", "=", "consu"],
        ["is_storable", "=", False],
    ]
    count = models.execute_kw(
        db, uid, password, "product.template", "search_count", [domain]
    )
    print(json.dumps({"result": int(count)}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
