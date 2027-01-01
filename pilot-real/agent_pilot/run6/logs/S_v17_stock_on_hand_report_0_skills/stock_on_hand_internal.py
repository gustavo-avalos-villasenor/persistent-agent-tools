#!/usr/bin/env python3
"""Sum on-hand quantity for storable products in internal Odoo locations."""
import json
import os
import urllib.request


def call(url, service, method, args):
    payload = {"jsonrpc": "2.0", "method": "call", "params": {"service": service, "method": method, "args": args}, "id": 1}
    req = urllib.request.Request(url.rstrip("/") + "/jsonrpc", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as response:
        result = json.load(response)
    if result.get("error"):
        raise RuntimeError(result["error"])
    return result["result"]


url = os.environ["ODOO_URL"]
db = os.environ["ODOO_DB"]
uid = call(url, "common", "authenticate", [db, os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {}])
if not uid:
    raise SystemExit("Odoo authentication failed")

domain = [["location_id.usage", "=", "internal"], ["product_id.detailed_type", "=", "product"]]
rows = call(url, "object", "execute_kw", [db, uid, os.environ["ODOO_PASSWORD"], "stock.quant", "read_group", [domain, ["quantity:sum"], []], {"lazy": False}])
total = sum(float(row.get("quantity", 0) or 0) for row in rows)
print(total)
