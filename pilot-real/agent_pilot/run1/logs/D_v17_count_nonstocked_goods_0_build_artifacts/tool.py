#!/usr/bin/env python3
"""Count active, non-stocked physical product templates in Odoo."""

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

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    env = {key: os.environ.get(key) for key in required}
    missing = [key for key, value in env.items() if not value]
    if missing:
        raise RuntimeError("missing required environment variable(s): " + ", ".join(missing))

    url = env["ODOO_URL"].rstrip("/")
    common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(env["ODOO_DB"], env["ODOO_USER"], env["ODOO_PASSWORD"], {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
    count = models.execute_kw(
        env["ODOO_DB"], uid, env["ODOO_PASSWORD"], "product.template", "search_count",
        [[("active", "=", True), ("type", "=", "consu"), ("tracking", "=", "none")]],
    )
    print(json.dumps({"result": count}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("tool.py: " + str(exc), file=sys.stderr)
        sys.exit(1)
