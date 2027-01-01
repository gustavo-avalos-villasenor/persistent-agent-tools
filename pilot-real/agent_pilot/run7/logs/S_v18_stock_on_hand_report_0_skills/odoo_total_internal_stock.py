#!/usr/bin/env python3
import os
import xmlrpc.client
from decimal import Decimal

url = os.environ["ODOO_URL"].rstrip("/")
db = os.environ["ODOO_DB"]
user = os.environ["ODOO_USER"]
password = os.environ["ODOO_PASSWORD"]

common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
uid = common.authenticate(db, user, password, {})
if not uid:
    raise SystemExit("Odoo authentication failed")
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

def call(model, method, args, kwargs=None):
    return models.execute_kw(db, uid, password, model, method, args, kwargs or {})

locations = call("stock.location", "search", [[("usage", "=", "internal")]])
quants = call(
    "stock.quant", "search_read",
    [[("location_id", "in", locations)]],
    {"fields": ["product_id", "quantity"]},
)
product_ids = sorted({q["product_id"][0] for q in quants if q.get("product_id")})
storable = set()
for start in range(0, len(product_ids), 500):
    rows = call(
        "product.product", "read", [product_ids[start:start + 500]],
        {"fields": ["product_tmpl_id"]},
    )
    tmpl_ids = sorted({r["product_tmpl_id"][0] for r in rows if r.get("product_tmpl_id")})
    # Older Odoo versions expose the storable classification as `type`;
    # newer versions may additionally expose `detailed_type`.  Reading only
    # `type` keeps this query compatible with both schemas.
    templates = call("product.template", "read", [tmpl_ids], {"fields": ["type"]})
    good_templates = {
        t["id"] for t in templates
        if t.get("type") == "product"
    }
    storable.update(r["id"] for r in rows if r.get("product_tmpl_id") and r["product_tmpl_id"][0] in good_templates)

total = sum((Decimal(str(q["quantity"])) for q in quants if q.get("product_id") and q["product_id"][0] in storable), Decimal("0"))
print(total)
