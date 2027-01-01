#!/usr/bin/env python3
"""Count product templates matching an active/type filter in Odoo."""

import json
import os
import sys
import xmlrpc.client


ALLOWED_TYPES = {"consu", "service", "combo"}


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def main():
    if len(sys.argv) != 2:
        fail("expected exactly one JSON parameter argument")
    try:
        params = json.loads(sys.argv[1])
    except (TypeError, json.JSONDecodeError) as exc:
        fail("invalid JSON parameters: " + str(exc))
    if not isinstance(params, dict):
        fail("parameters must be a JSON object")

    active = params.get("active", True)
    types = params.get("types", ["consu"])
    if not isinstance(active, bool):
        fail("active must be a boolean")
    if not isinstance(types, list) or not types or any(
        not isinstance(value, str) or value not in ALLOWED_TYPES for value in types
    ):
        fail("types must be a non-empty array containing only consu, service, or combo")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        fail("missing environment variable(s): " + ", ".join(missing))

    url = os.environ["ODOO_URL"].rstrip("/")
    try:
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common", allow_none=True)
        uid = common.authenticate(
            os.environ["ODOO_DB"], os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"], {}
        )
        if not uid:
            fail("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object", allow_none=True)
        count = models.execute_kw(
            os.environ["ODOO_DB"],
            uid,
            os.environ["ODOO_PASSWORD"],
            "product.template",
            "search_count",
            [[
                ("active", "=", active),
                ("type", "in", types),
                ("is_storable", "=", False),
            ]],
        )
    except SystemExit:
        raise
    except Exception as exc:
        fail("Odoo request failed: " + str(exc))

    print(json.dumps({"result": int(count)}, separators=(",", ":")))


if __name__ == "__main__":
    main()
