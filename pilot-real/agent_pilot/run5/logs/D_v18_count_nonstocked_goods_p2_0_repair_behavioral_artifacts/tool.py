#!/usr/bin/env python3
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
            raise ValueError("params must be a JSON object")
        active_only = params.get("active_only", True)
        nonstocked_types = params.get("nonstocked_types", ["consu"])
        excluded_types = params.get("excluded_types", ["service"])
        if not isinstance(active_only, bool):
            raise ValueError("active_only must be boolean")
        if not isinstance(nonstocked_types, list) or not all(isinstance(x, str) for x in nonstocked_types):
            raise ValueError("nonstocked_types must be a list of strings")
        if not isinstance(excluded_types, list) or not all(isinstance(x, str) for x in excluded_types):
            raise ValueError("excluded_types must be a list of strings")

        url = os.environ["ODOO_URL"].rstrip("/")
        db = os.environ["ODOO_DB"]
        user = os.environ["ODOO_USER"]
        password = os.environ["ODOO_PASSWORD"]
        common = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/common")
        uid = common.authenticate(db, user, password, {})
        if not uid:
            raise RuntimeError("Odoo authentication failed")
        models = xmlrpc.client.ServerProxy(url + "/xmlrpc/2/object")
        domain = []
        if active_only:
            domain.append(["active", "=", True])
        if nonstocked_types:
            domain.append(["type", "in", nonstocked_types])
        if excluded_types:
            domain.append(["type", "not in", excluded_types])
        # In current Odoo versions, both stocked and non-stocked goods use
        # type=consu.  is_storable is the field that controls inventory
        # management; services are still excluded by type above.
        domain.append(["is_storable", "=", False])
        result = models.execute_kw(db, uid, password, "product.template", "search_count", [domain])
        print(json.dumps({"result": int(result)}, separators=(",", ":")))
    except (KeyError, json.JSONDecodeError, ValueError, TypeError, OSError,
            xmlrpc.client.Error, xmlrpc.client.ProtocolError, RuntimeError) as exc:
        fail(str(exc))


if __name__ == "__main__":
    main()
