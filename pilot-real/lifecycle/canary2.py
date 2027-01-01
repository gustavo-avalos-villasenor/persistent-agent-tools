"""Canary v2 for the 16-operation lifecycle study (Odoo 15-19).

Business content (identical meaning in every version; seeded with each version's own
semantics, standing in for the vendor's data migration):
  stocked: Canary Stocked A 10, Canary Stocked B 5 (bought by the dozen),
           Canary Component X 20 (15 in WH/Stock, 5 in WH/Stock/Canary Shelf), Canary Component Y 30,
           Canary Lot Item 0 (lot-tracked), Canary Assembly 0, Canary Kit 0 (has a BOM: X x1, Y x2)
  non-stocked goods: Canary Consumable 1..3; service: Canary Service
  assets: Canary Press, Canary Press B, Canary Lathe (distractors)
  maintenance requests: two open, one finished
  manufacturing orders for Canary Kit: one confirmed, one draft
Expectations are in business terms (EXPECT for reads, write_check for writes).
"""
import json, os, subprocess, xmlrpc.client
USER, PWD, MASTER = "admin", "admin", "admin"
TPL, WORK = "canary2_tpl", "canary2"

EXPECT = {"stock_on_hand_report": 65.0, "count_nonstocked_goods": 3, "count_open_maintenance": 2,
          "count_purchase_uom_differs": 1, "count_confirmed_mos": 1, "count_low_stock": 4,
          "stock_by_location": 5.0}
PARAMS = {
    "maintenance_request": {"title": "Canary check request", "equipment": "Canary Press", "priority": 2},
    "create_stocked_product": {"name": "Canary new stocked", "quantity": 7},
    "internal_transfer": {"product": "Canary Stocked A", "quantity": 4, "dest": "WH/Stock/Canary Shelf"},
    "create_vendor": {"name": "Canary Vendor", "country_code": "BE"},
    "create_bom": {"product": "Canary Assembly", "components": [["Canary Component X", 2], ["Canary Component Y", 1]]},
    "create_mo": {"product": "Canary Kit", "quantity": 3},
    "create_lot": {"product": "Canary Lot Item", "lot": "CANARY-LOT-1"},
    "create_orderpoint": {"product": "Canary Stocked B", "min": 3, "max": 12},
    "scrap": {"product": "Canary Stocked A", "quantity": 2},
    "count_low_stock": {"threshold": 8},
    "stock_by_location": {"location": "WH/Stock/Canary Shelf"},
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

def stocked(v):
    if v in ("15", "16", "17"):
        return {"detailed_type": "product"}
    return {"type": "consu", "is_storable": True}

def lot_model(v):
    return "stock.production.lot" if v == "15" else "stock.lot"

def seed(url, v):
    x = _x(url, TPL)
    if x("product.template", "search_count", [("name", "=like", "Canary%")]):
        return "already seeded"
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    sh = x("stock.location", "search", [("name", "=", "Canary Shelf")])
    shelf = sh[0] if sh else x("stock.location", "create", {"name": "Canary Shelf", "location_id": wh, "usage": "internal"})
    unit = x("uom.uom", "search", [("name", "=", "Units")])[0]
    dz = x("uom.uom", "search", [("name", "=", "Dozens")])
    dozen = dz[0] if dz else None  # Odoo 19: purchase UoM concept removed (no uom_po_id, no Dozens by default)
    def mk(name, extra=None, po=None):
        vals = dict(name=name, uom_id=unit, **stocked(v), **(extra or {}))
        if po and v != "19":  # 19 removed uom_po_id (purchase UoM moved to packaging/uom_ids)
            vals["uom_po_id"] = po
        t = x("product.template", "create", vals)
        return t, x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
    def put(pid, loc, qty):
        q = x("stock.quant", "create", {"product_id": pid, "location_id": loc, "inventory_quantity": qty})
        _none_ok(x, "stock.quant", "action_apply_inventory", [q])
    _, a = mk("Canary Stocked A"); put(a, wh, 10)
    _, b = mk("Canary Stocked B", po=dozen); put(b, wh, 5)
    _, cx = mk("Canary Component X"); put(cx, wh, 15); put(cx, shelf, 5)
    _, cy = mk("Canary Component Y"); put(cy, wh, 30)
    mk("Canary Lot Item", {"tracking": "lot"})
    mk("Canary Assembly")
    kit_t, kit = mk("Canary Kit")
    x("mrp.bom", "create", {"product_tmpl_id": kit_t, "product_qty": 1, "type": "normal",
                            "bom_line_ids": [(0, 0, {"product_id": cx, "product_qty": 1}),
                                             (0, 0, {"product_id": cy, "product_qty": 2})]})
    for i in range(1, 4):
        x("product.template", "create", {"name": f"Canary Consumable {i}", "type": "consu",
                                         **({"detailed_type": "consu"} if v in ("15", "16", "17") else {})})
    x("product.template", "create", {"name": "Canary Service", "type": "service",
                                     **({"detailed_type": "service"} if v in ("15", "16", "17") else {})})
    eqs = {n: x("maintenance.equipment", "create", {"name": n}) for n in ["Canary Press", "Canary Press B", "Canary Lathe"]}
    done = x("maintenance.stage", "search", [("done", "=", True)], limit=1)[0]
    x("maintenance.request", "create", {"name": "Canary open 1", "equipment_id": eqs["Canary Press"]})
    x("maintenance.request", "create", {"name": "Canary open 2", "equipment_id": eqs["Canary Lathe"]})
    x("maintenance.request", "create", {"name": "Canary finished", "equipment_id": eqs["Canary Press B"], "stage_id": done})
    kit_uom = x("product.product", "read", [kit], fields=["uom_id"])[0]["uom_id"][0]
    bom = x("mrp.bom", "search", [("product_tmpl_id", "=", kit_t)])[0]
    m1 = x("mrp.production", "create", {"product_id": kit, "product_qty": 1, "product_uom_id": kit_uom, "bom_id": bom})
    x("mrp.production", "action_confirm", [m1])
    x("mrp.production", "create", {"product_id": kit, "product_qty": 1, "product_uom_id": kit_uom, "bom_id": bom})
    return "seeded"

def reset(url):
    db = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/db")
    if WORK in db.list():
        db.drop(MASTER, WORK)
    db.duplicate_database(MASTER, TPL, WORK)

def qty(x, name, loc_name=None):
    pid = x("product.product", "search", [("name", "=", name)])[0]
    ctx = {}
    if loc_name:
        ctx["location"] = x("stock.location", "search", [("complete_name", "=", loc_name)])[0]
    return x("product.product", "read", [pid], fields=["qty_available"], context=ctx)[0]["qty_available"]

def write_check(op, x, p, v):
    """Business-level acceptance of a write on the canary (expressed per business meaning)."""
    if op == "maintenance_request":
        r = x("maintenance.request", "search_read", [("name", "=", p["title"])], fields=["equipment_id", "priority", "maintenance_type"])
        return (len(r) == 1 and r[0]["equipment_id"] and x("maintenance.equipment", "read", [r[0]["equipment_id"][0]], fields=["name"])[0]["name"] == p["equipment"]
                and r[0]["priority"] == str(p["priority"]) and r[0]["maintenance_type"] == "corrective")
    if op == "create_stocked_product":
        return abs(qty(x, p["name"]) - p["quantity"]) < 1e-9
    if op == "internal_transfer":
        return abs(qty(x, p["product"], p["dest"]) - 4) < 1e-9 and abs(qty(x, p["product"]) - 10) < 1e-9
    if op == "create_vendor":
        r = x("res.partner", "search_read", [("name", "=", p["name"])], fields=["is_company", "country_id", "category_id"])
        code = x("res.country", "read", [r[0]["country_id"][0]], fields=["code"])[0]["code"] if r and r[0]["country_id"] else None
        tags = [t["name"] for t in x("res.partner.category", "read", r[0]["category_id"], fields=["name"])] if r else []
        return len(r) == 1 and r[0]["is_company"] and code == p["country_code"] and "Vendor" in tags
    if op == "create_bom":
        t = x("product.template", "search", [("name", "=", p["product"])])[0]
        boms = x("mrp.bom", "search_read", [("product_tmpl_id", "=", t)], fields=["bom_line_ids"])
        if len(boms) != 1:
            return False
        lines = x("mrp.bom.line", "read", boms[0]["bom_line_ids"], fields=["product_id", "product_qty"])
        got = sorted((l["product_id"][1].split("] ")[-1], l["product_qty"]) for l in lines)
        return got == sorted((n, float(q)) for n, q in p["components"])
    if op == "create_mo":
        pid = x("product.product", "search", [("name", "=", p["product"])])[0]
        mos = x("mrp.production", "search_read", [("product_id", "=", pid), ("product_qty", "=", p["quantity"])],
                fields=["state", "move_raw_ids"])
        if len(mos) != 1 or mos[0]["state"] != "confirmed":
            return False
        raw = x("stock.move", "read", mos[0]["move_raw_ids"], fields=["product_id", "product_uom_qty"])
        got = sorted((m["product_id"][1].split("] ")[-1], m["product_uom_qty"]) for m in raw)
        return got == [("Canary Component X", 3.0), ("Canary Component Y", 6.0)]
    if op == "create_lot":
        lots = x(lot_model(v), "search_read", [("name", "=", p["lot"])], fields=["product_id"])
        return len(lots) == 1 and lots[0]["product_id"][1].endswith(p["product"])
    if op == "create_orderpoint":
        pid = x("product.product", "search", [("name", "=", p["product"])])[0]
        ops = x("stock.warehouse.orderpoint", "search_read", [("product_id", "=", pid)], fields=["product_min_qty", "product_max_qty"])
        return len(ops) == 1 and ops[0]["product_min_qty"] == p["min"] and ops[0]["product_max_qty"] == p["max"]
    if op == "scrap":
        return abs(qty(x, p["product"]) - 8) < 1e-9
    raise KeyError(op)

def check(op, tool_dir, url, v):
    reset(url)
    p = PARAMS.get(op, {})
    env = dict(os.environ, ODOO_URL=url, ODOO_DB=WORK, ODOO_USER=USER, ODOO_PASSWORD=PWD)
    pr = subprocess.run(["python3", "tool.py", json.dumps(p)], cwd=tool_dir, env=env,
                        capture_output=True, text=True, timeout=180)
    try:
        res = json.loads(pr.stdout.strip().splitlines()[-1])["result"]
    except Exception:
        return False, "tool error: " + (pr.stderr.strip().splitlines() or ["?"])[-1][-160:]
    if op in EXPECT:
        try:
            ok = abs(float(res) - EXPECT[op]) < 1e-6
        except (TypeError, ValueError):
            ok = False
        return ok, f"returned {res}, expected {EXPECT[op]}"
    try:
        ok = write_check(op, _x(url, WORK), p, v)
    except Exception as e:
        return False, "acceptance check error: " + str(e).strip().splitlines()[-1][:160]
    return ok, "effect as expected" if ok else "effect not as expected"
