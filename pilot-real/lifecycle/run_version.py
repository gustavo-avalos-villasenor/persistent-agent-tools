"""Lifecycle study runner: evaluate the current tool set on one Odoo version.

For every operation, the current tool is the newest tools/<op>/vNN/tool.py with NN <= version
(v15 = original; later dirs = repairs written after a break was observed). For each tool:
  1. canary verdict on that version (canary2.check),
  2. production run on the version's demo database with fresh fixtures,
  3. production judgment by a version-aware reference oracle computed through an
     independent path (product qty_available, raw record reads), never the tool's query.
Outcome: correct / loud (error) / silent (wrong result reported as success) / retired
(the business capability no longer exists in this version).
Usage: python3 -I run_version.py VERSION  -> results/v{VERSION}.json
"""
import json, os, subprocess, sys, time, xmlrpc.client
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import canary2 as C

URLS = {"15": "http://127.0.0.1:8073", "16": "http://127.0.0.1:8071", "17": "http://127.0.0.1:8069",
        "18": "http://127.0.0.1:8070", "19": "http://127.0.0.1:8072"}
READS = ["stock_on_hand_report", "count_nonstocked_goods", "count_open_maintenance",
         "count_purchase_uom_differs", "count_confirmed_mos", "count_low_stock", "stock_by_location"]
WRITES = ["create_stocked_product", "internal_transfer", "create_vendor", "maintenance_request",
          "create_bom", "create_mo", "create_lot", "create_orderpoint", "scrap"]
RETIRED = {("count_purchase_uom_differs", "19"): "Odoo 19 removed the purchase unit of measure (uom_po_id)"}

MAX_TOOL = None  # --pre: only tools written for earlier versions (state just after the upgrade)

def current_tool(op, v):
    lim = int(v) if MAX_TOOL is None else MAX_TOOL
    vs = sorted(int(d.name[1:]) for d in (HERE / "tools" / op).iterdir() if d.name.startswith("v") and int(d.name[1:]) <= lim)
    return vs[-1], HERE / "tools" / op / f"v{vs[-1]}"

def run_tool(tdir, url, db, params):
    env = dict(os.environ, ODOO_URL=url, ODOO_DB=db, ODOO_USER="admin", ODOO_PASSWORD="admin")
    t0 = time.time()
    pr = subprocess.run(["python3", "tool.py", json.dumps(params)], cwd=tdir, env=env, capture_output=True, text=True, timeout=180)
    try:
        return json.loads(pr.stdout.strip().splitlines()[-1])["result"], None, time.time() - t0
    except Exception:
        return None, (pr.stderr.strip().splitlines() or ["?"])[-1][-200:], time.time() - t0

def storable_ids(x, v):
    dom = [("detailed_type", "=", "product")] if v in ("15", "16", "17") else [("is_storable", "=", True)]
    return x("product.product", "search", dom)

def setup(x, v, tag):
    """Fresh production fixtures for this run (version-aware, part of the evaluation harness)."""
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    unit = x("uom.uom", "search", [("name", "=", "Units")])[0]
    def mk(name, q=0, extra=None):
        t = x("product.template", "create", dict(name=name, uom_id=unit, **C.stocked(v), **(extra or {})))
        pid = x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
        if q:
            qq = x("stock.quant", "create", {"product_id": pid, "location_id": wh, "inventory_quantity": q})
            C._none_ok(x, "stock.quant", "action_apply_inventory", [qq])
        return t, pid
    _, cx = mk(f"LC Comp X {tag}", 40); _, cy = mk(f"LC Comp Y {tag}", 40)
    mk(f"LC Assembly {tag}"); mk(f"LC Lot Item {tag}", 0, {"tracking": "lot"})
    kt, _ = mk(f"LC Kit {tag}")
    x("mrp.bom", "create", {"product_tmpl_id": kt, "product_qty": 1, "type": "normal",
                            "bom_line_ids": [(0, 0, {"product_id": cx, "product_qty": 1}), (0, 0, {"product_id": cy, "product_qty": 2})]})
    if not x("maintenance.equipment", "search_count", [("name", "=", "Hydraulic Press P-101")]):
        x("maintenance.equipment", "create", {"name": "Hydraulic Press P-101"})
    if not x("stock.location", "search_count", [("complete_name", "=", "WH/Stock/Shelf 1")]):
        x("stock.location", "create", {"name": "Shelf 1", "location_id": wh, "usage": "internal"})

def prod_params(tag):
    return {"maintenance_request": {"title": f"LC request {tag}", "equipment": "Hydraulic Press P-101", "priority": 1},
            "create_stocked_product": {"name": f"LC Stocked {tag}", "quantity": 6},
            "internal_transfer": {"product": f"LC Comp X {tag}", "quantity": 2, "dest": "WH/Stock/Shelf 1"},
            "create_vendor": {"name": f"LC Vendor {tag}", "country_code": "MX"},
            "create_bom": {"product": f"LC Assembly {tag}", "components": [[f"LC Comp X {tag}", 2], [f"LC Comp Y {tag}", 1]]},
            "create_mo": {"product": f"LC Kit {tag}", "quantity": 2},
            "create_lot": {"product": f"LC Lot Item {tag}", "lot": f"LC-LOT-{tag}"},
            "create_orderpoint": {"product": f"LC Comp X {tag}", "min": 5, "max": 25},
            "scrap": {"product": f"LC Comp Y {tag}", "quantity": 3},
            "count_low_stock": {"threshold": 8}, "stock_by_location": {"location": "WH/Stock/Shelf 1"}}

def read_truth(op, x, v, p):
    sids = storable_ids(x, v)
    if op == "stock_on_hand_report":
        return round(sum(r["qty_available"] for r in x("product.product", "read", sids, fields=["qty_available"])), 3)
    if op == "count_nonstocked_goods":
        if v in ("15", "16", "17"):
            return len(x("product.template", "search", [("detailed_type", "=", "consu")]))
        return len(x("product.template", "search", [("type", "=", "consu"), ("is_storable", "=", False)]))
    if op == "count_open_maintenance":
        st = {s["id"]: s["done"] for s in x("maintenance.stage", "search_read", [], fields=["done"])}
        return sum(1 for r in x("maintenance.request", "search_read", [], fields=["stage_id", "archive"]) if not r["archive"] and not st[r["stage_id"][0]])
    if op == "count_purchase_uom_differs":
        ts = x("product.template", "search_read", [], fields=["type", "uom_id", "uom_po_id"])
        return sum(1 for t in ts if t["type"] != "service" and t["uom_id"][0] != t["uom_po_id"][0])
    if op == "count_confirmed_mos":
        return sum(1 for m in x("mrp.production", "search_read", [], fields=["state"]) if m["state"] == "confirmed")
    if op == "count_low_stock":
        return sum(1 for r in x("product.product", "read", sids, fields=["qty_available"]) if r["qty_available"] < p["threshold"])
    if op == "stock_by_location":
        loc = x("stock.location", "search", [("complete_name", "=", p["location"])])[0]
        return round(sum(r["qty_available"] for r in x("product.product", "read", sids, fields=["qty_available"], context={"location": loc})), 3)

def write_ok(op, x, v, p):
    q = lambda name, loc=None: C.qty(x, name, loc)
    if op == "create_stocked_product":
        return abs(q(p["name"]) - p["quantity"]) < 1e-9 and C.storable_ok(x, v, p["name"]) if hasattr(C, "storable_ok") else abs(q(p["name"]) - p["quantity"]) < 1e-9
    if op == "internal_transfer":
        return abs(q(p["product"], p["dest"]) - p["quantity"]) < 1e-9 and abs(q(p["product"]) - 40) < 1e-9
    if op == "scrap":
        return abs(q(p["product"]) - 37) < 1e-9
    if op == "create_mo":
        pid = x("product.product", "search", [("name", "=", p["product"])])[0]
        mos = x("mrp.production", "search_read", [("product_id", "=", pid)], fields=["state", "product_qty", "move_raw_ids", "bom_id"])
        if len(mos) != 1 or mos[0]["state"] != "confirmed" or mos[0]["product_qty"] != p["quantity"]:
            return False
        lines = x("mrp.bom.line", "search_read", [("bom_id", "=", mos[0]["bom_id"][0])], fields=["product_id", "product_qty"])
        want = sorted((l["product_id"][0], l["product_qty"] * p["quantity"]) for l in lines)
        got = sorted((m["product_id"][0], m["product_uom_qty"]) for m in x("stock.move", "read", mos[0]["move_raw_ids"], fields=["product_id", "product_uom_qty"]))
        return got == want
    return C.write_check(op, x, p, v)

def main():
    global MAX_TOOL
    v = sys.argv[1]; url = URLS[v]
    pre = "--pre" in sys.argv
    if pre:
        MAX_TOOL = int(v) - 1
    xp = C._x(url, "pilot")
    tag = f"v{v}-{int(time.time()) % 100000}"
    setup(xp, v, tag)
    P = prod_params(tag)
    out = []
    for op in READS + WRITES:  # reads first: their truths are not disturbed by this run's writes
        tv, tdir = current_tool(op, v)
        rec = {"version": v, "op": op, "tool_version": tv, "stale": tv < int(v), "phase": "pre_repair" if pre else "post_repair"}
        if (op, v) in RETIRED:
            rec.update(outcome="retired", note=RETIRED[(op, v)])
        can_ok, can_msg = C.check(op, tdir, url, v) if (op, v) not in RETIRED else (False, "retired")
        rec.update(canary="pass" if can_ok else "flag", canary_msg=can_msg)
        p = P.get(op, {})
        res, err, secs = run_tool(tdir, url, "pilot", p)
        rec.update(result=res, error=err, seconds=round(secs, 2))
        if "outcome" not in rec:
            if res is None:
                rec["outcome"] = "loud"
            else:
                try:
                    if op in READS:
                        truth = read_truth(op, xp, v, p); rec["truth"] = truth
                        ok = abs(float(res) - float(truth)) < 1e-6
                    else:
                        ok = write_ok(op, xp, v, p)
                except Exception as e:
                    ok = False; rec["oracle_error"] = str(e).strip().splitlines()[-1][:160]
                rec["outcome"] = "correct" if ok else "silent"
        out.append(rec)
        print(f"v{v} {op:28s} tool=v{tv}{'*' if rec['stale'] else ' '} canary={rec['canary']:4s} prod={rec['outcome']:8s} "
              f"{('res=' + str(res)) if res is not None else ''} {('truth=' + str(rec.get('truth'))) if 'truth' in rec else ''} {err or ''}")
    (HERE / "results").mkdir(exist_ok=True)
    json.dump(out, open(HERE / "results" / f"v{v}{'_pre' if pre else ''}.json", "w"), indent=1)

if __name__ == "__main__":
    main()
