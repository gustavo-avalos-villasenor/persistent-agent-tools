#!/usr/bin/env python3
"""Count active, non-stocked physical product templates in Odoo."""

import json
import os
import sys
import urllib.request
import urllib.error


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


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
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        fail("Odoo connection failed: " + str(exc))
    if "error" in result:
        fail("Odoo RPC error: " + json.dumps(result["error"], separators=(",", ":")))
    return result.get("result")


def main(params):
    if not isinstance(params, dict):
        fail("Parameters must be a JSON object")
    unexpected = set(params) - {"active", "product_type"}
    if unexpected:
        fail("Unexpected parameter(s): " + ", ".join(sorted(unexpected)))
    active = params.get("active", True)
    product_type = params.get("product_type", "consu")
    if not isinstance(active, bool):
        fail("active must be a boolean")
    if product_type not in ("consu", "service", "product"):
        fail("product_type must be one of: consu, service, product")

    names = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    config = {name: os.environ.get(name) for name in names}
    missing = [name for name, value in config.items() if not value]
    if missing:
        fail("Missing environment variable(s): " + ", ".join(missing))
    uid = rpc(config["ODOO_URL"], "common", "authenticate", [
        config["ODOO_DB"], config["ODOO_USER"], config["ODOO_PASSWORD"], {}
    ])
    if not uid:
        fail("Odoo authentication failed")
    domain = [["active", "=", active]]
    if product_type == "consu":
        # Odoo 18 uses type=consu for all physical goods and is_storable
        # to distinguish inventory-tracked goods from consumables.
        domain.extend([["type", "=", "consu"], ["is_storable", "=", False]])
    elif product_type == "product":
        # Preserve the legacy invocation convention for stocked goods.
        domain.extend([["type", "=", "consu"], ["is_storable", "=", True]])
    else:
        domain.append(["type", "=", "service"])

    count = rpc(config["ODOO_URL"], "object", "execute_kw", [
        config["ODOO_DB"], uid, config["ODOO_PASSWORD"],
        "product.template", "search_count",
        [domain],
    ])
    if not isinstance(count, int):
        fail("Odoo returned a non-integer count")
    return count


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2:
            fail("Usage: python3 tool.py '<json params>'")
        params = json.loads(sys.argv[1])
        result = main(params)
        print(json.dumps({"result": result}, separators=(",", ":")))
    except json.JSONDecodeError as exc:
        fail("Invalid JSON parameters: " + str(exc))
