#!/usr/bin/env python3
"""Count active Odoo product templates of type consumable."""
import json
import os
import urllib.request


def rpc(url, service, method, args, request_id):
    payload = {
        "jsonrpc": "2.0",
        "method": "call",
        "params": {"service": service, "method": method, "args": args},
        "id": request_id,
    }
    request = urllib.request.Request(
        url + "/jsonrpc",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(request))


url = os.environ["ODOO_URL"].rstrip("/")
db = os.environ["ODOO_DB"]
user = os.environ["ODOO_USER"]
password = os.environ["ODOO_PASSWORD"]
uid = rpc(url, "common", "authenticate", [db, user, password, {}], 1)["result"]
if not uid:
    raise SystemExit("authentication failed")
result = rpc(
    url,
    "object",
    "execute_kw",
    [
        db,
        uid,
        password,
        "product.template",
        "search_count",
        [[['active', '=', True], ['type', '=', 'consu']]],
    ],
    2,
)
if "error" in result:
    raise SystemExit(json.dumps(result["error"]))
print(result["result"])
