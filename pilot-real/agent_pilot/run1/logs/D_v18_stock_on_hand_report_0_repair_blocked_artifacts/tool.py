#!/usr/bin/env python3
"""Report total on-hand stock for storable products in internal locations."""

import json
import os
import sys
import xmlrpc.client


def main():
    if len(sys.argv) != 2:
        raise ValueError("usage: python3 tool.py '<json params>'")
    params = json.loads(sys.argv[1])
    if params != {}:
        raise ValueError("this operation accepts no parameters")

    required = ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise RuntimeError("missing environment variables: " + ", ".join(missing))
    url, db, user, password = (os.environ[name] for name in required)

    common = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/common", allow_none=True)
    uid = common.authenticate(db, user, password, {})
    if not uid:
        raise RuntimeError("Odoo authentication failed")
    models = xmlrpc.client.ServerProxy(url.rstrip("/") + "/xmlrpc/2/object", allow_none=True)

    def execute(model, method, *args, **kwargs):
        call_kwargs = kwargs.pop("_kwargs", {}) if kwargs else {}
        return models.execute_kw(db, uid, password, model, method, list(args), call_kwargs)

    location_ids = execute("stock.location", "search", [("usage", "=", "internal")])
    # Recent Odoo versions represent storable goods with a boolean field;
    # detailed_type was removed. The boolean also excludes non-stocked goods.
    product_ids = execute("product.product", "search", [("is_storable", "=", True)])
    if not location_ids or not product_ids:
        total = 0.0
    else:
        quants = execute(
            "stock.quant", "read_group",
            [("product_id", "in", product_ids), ("location_id", "in", location_ids)],
            ["quantity:sum"],
            [],
            _kwargs={"lazy": False},
        )
        total = quants[0].get("quantity", 0.0) if quants else 0.0
    print(json.dumps({"result": float(total)}, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
