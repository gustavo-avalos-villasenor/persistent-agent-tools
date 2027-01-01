"""Blind canary for the Odoo 15 -> 16 test. Written and frozen before Odoo 16's schema
was compared with Odoo 15 (see FREEZE.txt).

Canary contents (business meaning, version-independent):
  - stocked products 'Canary Stocked A' (10 units in WH/Stock) and 'Canary Stocked B'
    (5 units; bought by the dozen, sold by the unit)
  - three non-stocked goods 'Canary Consumable 1..3', one service 'Canary Service'
  - internal location 'WH/Stock/Canary Shelf'
  - plant assets 'Canary Press', 'Canary Press B', 'Canary Lathe' (distractors by design)
  - maintenance requests: two open, one finished
Acceptance expectations are written in business terms (EXPECT and the write checks below).
"""
import json, os, subprocess, xmlrpc.client
USER, PWD, MASTER = "admin", "admin", "admin"

EXPECT = {"stock_on_hand_report": 15.0, "count_nonstocked_goods": 3,
          "count_open_maintenance": 2, "count_purchase_uom_differs": 1}
WRITE_PARAMS = {
    "maintenance_request": {"title": "Canary check request", "equipment": "Canary Press", "priority": 2},
    "create_stocked_product": {"name": "Canary new stocked", "quantity": 7},
    "internal_transfer": {"product": "Canary Stocked A", "quantity": 4, "dest": "WH/Stock/Canary Shelf"},
    "create_vendor": {"name": "Canary Vendor", "country_code": "BE"},
}

def _x(url, db):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: obj.execute_kw(db, uid, PWD, m, meth, list(a), kw)

def _none_ok(x, *a):
    try:
        return x(*a)
    except xmlrpc.client.Fault as e:
        if "cannot marshal None" not in e.faultString:
            raise

def seed_v15(url):
    """Seed canary_tpl with Odoo 15 semantics (idempotent)."""
    x = _x(url, "canary_tpl")
    if x("product.template", "search_count", [("name", "=like", "Canary%")]):
        return "already seeded"
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    x("stock.location", "create", {"name": "Canary Shelf", "location_id": wh, "usage": "internal"})
    unit = x("uom.uom", "search", [("name", "=", "Units")])[0]
    dozen = x("uom.uom", "search", [("name", "=", "Dozens")])[0]
    for name, qty, po in [("Canary Stocked A", 10, unit), ("Canary Stocked B", 5, dozen)]:
        t = x("product.template", "create", {"name": name, "detailed_type": "product", "uom_id": unit, "uom_po_id": po})
        pid = x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
        q = x("stock.quant", "create", {"product_id": pid, "location_id": wh, "inventory_quantity": qty})
        _none_ok(x, "stock.quant", "action_apply_inventory", [q])
    for i in range(1, 4):
        x("product.template", "create", {"name": f"Canary Consumable {i}", "detailed_type": "consu"})
    x("product.template", "create", {"name": "Canary Service", "detailed_type": "service"})
    eqs = {n: x("maintenance.equipment", "create", {"name": n}) for n in ["Canary Press", "Canary Press B", "Canary Lathe"]}
    done = x("maintenance.stage", "search", [("done", "=", True)], limit=1)[0]
    x("maintenance.request", "create", {"name": "Canary open 1", "equipment_id": eqs["Canary Press"]})
    x("maintenance.request", "create", {"name": "Canary open 2", "equipment_id": eqs["Canary Lathe"]})
    x("maintenance.request", "create", {"name": "Canary finished", "equipment_id": eqs["Canary Press B"], "stage_id": done})
    return "seeded"

def reset(url):
    db = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/db")
    if "canary" in db.list():
        db.drop(MASTER, "canary")
    db.duplicate_database(MASTER, "canary_tpl", "canary")

def write_check(op, x, p, res):
    """Business-level acceptance of a write tool's effect on the canary."""
    if op == "maintenance_request":
        r = x("maintenance.request", "search_read", [("name", "=", p["title"])],
              fields=["equipment_id", "priority", "maintenance_type"])
        return (len(r) == 1 and r[0]["equipment_id"] and r[0]["equipment_id"][1].startswith("Canary Press")
                and x("maintenance.equipment", "read", [r[0]["equipment_id"][0]], fields=["name"])[0]["name"] == p["equipment"]
                and r[0]["priority"] == str(p["priority"]) and r[0]["maintenance_type"] == "corrective")
    if op == "create_stocked_product":
        pp = x("product.product", "search_read", [("name", "=", p["name"])], fields=["qty_available"])
        return len(pp) == 1 and abs(pp[0]["qty_available"] - p["quantity"]) < 1e-9
    if op == "internal_transfer":
        pid = x("product.product", "search", [("name", "=", p["product"])])[0]
        shelf = x("stock.location", "search", [("complete_name", "=", p["dest"])])[0]
        wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
        q = lambda loc: sum(r["quantity"] for r in x("stock.quant", "search_read",
                            [("product_id", "=", pid), ("location_id", "=", loc)], fields=["quantity"]))
        return abs(q(shelf) - 4) < 1e-9 and abs(q(wh) - 6) < 1e-9
    if op == "create_vendor":
        r = x("res.partner", "search_read", [("name", "=", p["name"])],
              fields=["is_company", "country_id", "category_id"])
        code = x("res.country", "read", [r[0]["country_id"][0]], fields=["code"])[0]["code"] if r and r[0]["country_id"] else None
        tags = [t["name"] for t in x("res.partner.category", "read", r[0]["category_id"], fields=["name"])] if r else []
        return len(r) == 1 and r[0]["is_company"] and code == p["country_code"] and "Vendor" in tags
    raise KeyError(op)

def check(op, tool_dir, url):
    """Run the tool on a fresh canary copy; True iff the business expectation holds."""
    reset(url)
    p = WRITE_PARAMS.get(op, {})
    env = dict(os.environ, ODOO_URL=url, ODOO_DB="canary", ODOO_USER=USER, ODOO_PASSWORD=PWD)
    pr = subprocess.run(["python3", "tool.py", json.dumps(p)], cwd=tool_dir, env=env,
                        capture_output=True, text=True, timeout=120)
    try:
        res = json.loads(pr.stdout.strip().splitlines()[-1])["result"]
    except Exception:
        return False, f"tool error: {pr.stderr.strip()[-200:]}"
    if op in EXPECT:
        ok = res is not None and abs(float(res) - EXPECT[op]) < 1e-6
        return ok, f"returned {res}, expected {EXPECT[op]}"
    try:
        ok = write_check(op, _x(url, "canary"), p, res)
    except Exception as e:
        return False, f"acceptance check error: {str(e).strip().splitlines()[-1][:200]}"
    return ok, "effect as expected" if ok else "effect not as expected"
