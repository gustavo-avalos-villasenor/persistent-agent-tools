#!/usr/bin/env python3
"""Report total on-hand quantity for storable products in internal locations."""

import json
import os
import sys
import urllib.error
import urllib.request


class OdooError(RuntimeError):
    pass


def rpc(url, service, method, args):
    payload = json.dumps({
        "jsonrpc": "2.0",
        "method": "call",
        "params": {"service": service, "method": method, "args": args},
        "id": 1,
    }).encode("utf-8")
    request = urllib.request.Request(
        url.rstrip("/") + "/jsonrpc",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise OdooError("Odoo JSON-RPC request failed") from exc
    if body.get("error"):
        error = body["error"].get("data", {}).get("message") or body["error"].get("message") or "Odoo RPC error"
        raise OdooError(str(error))
    return body.get("result")


def main():
    if len(sys.argv) != 2:
        raise ValueError("usage: python3 tool.py '<json params>'")
    params = json.loads(sys.argv[1])
    if params != {}:
        raise ValueError("params must be an empty JSON object")

    names = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    config = {name: os.environ.get(name) for name in names}
    missing = [name for name, value in config.items() if not value]
    if missing:
        raise OdooError("missing required environment variable(s): " + ", ".join(missing))

    uid = rpc(config["ODOO_URL"], "common", "login", [
        config["ODOO_DB"], config["ODOO_USER"], config["ODOO_PASSWORD"]
    ])
    if not uid:
        raise OdooError("Odoo authentication failed")

    # Filter quants through both related records. Quant quantities in internal
    # locations are summed once, including negative quantities and all owners.
    records = rpc(config["ODOO_URL"], "object", "execute_kw", [
        config["ODOO_DB"], uid, config["ODOO_PASSWORD"], "stock.quant", "search_read",
        [[
            ["location_id.usage", "=", "internal"],
            ["product_id.detailed_type", "=", "product"],
        ]],
        {"fields": ["quantity"], "limit": 0},
    ])
    total = sum(float(record["quantity"]) for record in records)
    print(json.dumps({"result": total}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
