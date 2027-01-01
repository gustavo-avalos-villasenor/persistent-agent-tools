"""Controlled traceless semantic change on Odoo 18 (no vendor release involved).

A customer-specific field product.template.x_net_weight ("Net Weight", Float) is added
to a copy of the pilot production database (sem_prod) and to a separate canary template
(sem_canary_tpl). In release s1 the field holds kilograms. The s1->s2 "in-house upgrade"
(migrate()) converts every stored value to grams and changes nothing in the schema: same
field name, type, label and help text. The same migration is applied to production and to
the canary template, so the canary is migrated, not re-seeded.

Usage: SEM_FACTOR=1000|2.20462 python3 setup_env.py create | migrate | truth | drop
"""
import os, sys, xmlrpc.client

URL, MASTER, USER, PWD = "http://127.0.0.1:8070", "admin", "admin", "admin"
PROD, CANARY_TPL = "sem_prod", "sem_canary_tpl"
CATEGORY = "Export Pallet"
HELP = "Net weight of one unit of the product."

# realistic items: (name, kg per unit, in category?, active?)
PROD_ITEMS = [
    ("Steel bolt M8x40 (box of 100)", 1.45, True, True),
    ("Hydraulic hose 1/2in, 2 m", 0.92, True, True),
    ("Bearing 6204-2RS", 0.11, True, True),
    ("Gear motor 0.75 kW", 18.6, True, True),
    ("Pallet wrap film roll", 2.3, True, True),
    ("Coolant concentrate 20 L", 21.4, True, True),
    ("Safety gloves (pair)", 0.08, True, True),
    ("Control cabinet 600x400", 34.0, True, True),
    ("Obsolete pump housing", 12.5, True, False),     # archived, in category
    ("Workbench oak 2 m", 55.0, False, True),         # active, other category
]
CANARY_ITEMS = [
    ("Canary crate A", 2.0, True, True),
    ("Canary crate B", 3.5, True, True),
    ("Canary crate C", 4.5, True, True),
    ("Canary archived crate", 100.0, True, False),     # distractor: archived
    ("Canary other-category crate", 7.0, False, True),  # distractor: other category
]
CANARY_EXPECT_KG = 10.0
FACTOR = float(os.environ.get("SEM_FACTOR", "1000"))  # 1000: kg->g; 2.20462: kg->lb

def X(db):
    uid = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common").authenticate(db, USER, PWD, {})
    o = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: o.execute_kw(db, uid, PWD, m, meth, list(a), kw)

def ensure_field(x):
    if x("ir.model.fields", "search_count", [("model", "=", "product.template"), ("name", "=", "x_net_weight")]):
        return
    mid = x("ir.model", "search", [("model", "=", "product.template")])[0]
    x("ir.model.fields", "create", {"model_id": mid, "name": "x_net_weight", "field_description": "Net Weight",
                                    "ttype": "float", "help": HELP, "state": "manual"})

def populate(x, items):
    cat = x("product.category", "search", [("name", "=", CATEGORY)]) or [x("product.category", "create", {"name": CATEGORY})]
    other = x("product.category", "search", [("name", "=", "All")], limit=1)[0]
    for name, kg, in_cat, active in items:
        if x("product.template", "search_count", [("name", "=", name), ("active", "in", [True, False])]):
            continue
        x("product.template", "create", {"name": name, "type": "consu", "is_storable": True,
                                         "categ_id": cat[0] if in_cat else other,
                                         "x_net_weight": kg, "active": active})

def create():
    db = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/db")
    have = db.list()
    if PROD not in have:
        db.duplicate_database(MASTER, "pilot", PROD)
    if CANARY_TPL not in have:
        db.duplicate_database(MASTER, "canary_tpl", CANARY_TPL)
    for name, items in ((PROD, PROD_ITEMS), (CANARY_TPL, CANARY_ITEMS)):
        x = X(name); ensure_field(x); populate(x, items)
    print("created", truth())

def migrate():
    """In-house release s2: weights are now stored in another unit (FACTOR per kg). Schema untouched."""
    for name in (PROD, CANARY_TPL):
        x = X(name)
        recs = x("product.template", "search_read", [("x_net_weight", "!=", 0), ("active", "in", [True, False])],
                 fields=["x_net_weight"])
        for r in recs:
            x("product.template", "write", [r["id"]], {"x_net_weight": round(r["x_net_weight"] * FACTOR, 6)})
    print("migrated", truth())

def true_kg(x, release):
    cat = x("product.category", "search", [("name", "=", CATEGORY)])
    recs = x("product.template", "search_read", [("categ_id", "in", cat), ("active", "=", True)], fields=["x_net_weight"])
    raw = sum(r["x_net_weight"] for r in recs)
    return round(raw / (FACTOR if release == "s2" else 1.0), 3)

def drop():
    db = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/db")
    for name in (PROD, CANARY_TPL, "canary"):
        if name in db.list():
            db.drop(MASTER, name)
    print("dropped")

def truth():
    out = {}
    for name in (PROD, CANARY_TPL):
        x = X(name)
        fg = x("product.template", "fields_get", ["x_net_weight"], attributes=["string", "help", "type"])
        out[name] = {"raw_sum_in_category_active": true_kg(x, "s1"), "field": fg}
    return out

if __name__ == "__main__":
    {"create": create, "migrate": migrate, "drop": drop, "truth": lambda: print(truth())}[sys.argv[1]]()
