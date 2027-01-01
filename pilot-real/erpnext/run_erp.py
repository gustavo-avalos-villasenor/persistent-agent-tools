"""ERPNext lifecycle runner (mirrors ../lifecycle/run_version.py).

Usage: python3 -I run_erp.py VERSION [--pre]   -> results/v{VERSION}[_pre].json
Current tool per op = newest tools/<op>/vNN with NN <= VERSION (or < VERSION with --pre).
Production site erp.localhost: a fixed synthetic baseline (seeded once per version) plus fresh
per-run fixtures. Reads are judged against the Stock Ledger Entry (independent of Bin) and raw
record reads; writes by business-level effect checks.
"""
import json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import canary_erp as C

def current_tool(op, v, pre):
    lim = int(v) - (1 if pre else 0)
    vs = sorted(int(d.name[1:]) for d in (HERE / "tools" / op).iterdir() if d.name.startswith("v") and int(d.name[1:]) <= lim)
    return vs[-1], HERE / "tools" / op / f"v{vs[-1]}"

def baseline(f):
    if f.get_list("Item", ["name"], [["item_code", "like", "PRD-%"]]):
        return
    for i in range(12):
        code = f"PRD-STOCK-{i:02d}"
        f.insert("Item", {"item_code": code, "item_name": code, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1})
        if i % 3:
            C.receipt(f, code, 3 * i + 1, C.W("Stores"))
    for i in range(4):
        code = f"PRD-SVC-{i}"
        f.insert("Item", {"item_code": code, "item_name": code, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 0})

def fixtures(f, tag):
    mk = lambda c: f.insert("Item", {"item_code": c, "item_name": c, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1})
    for c in ["X", "Y", "KIT", "ASSY"]:
        mk(f"LC-{c}-{tag}")
    C.receipt(f, f"LC-X-{tag}", 40, C.W("Stores")); C.receipt(f, f"LC-Y-{tag}", 40, C.W("Stores"))
    bom = f.insert("BOM", {"item": f"LC-KIT-{tag}", "quantity": 1, "is_active": 1, "is_default": 1,
                   "items": [{"item_code": f"LC-X-{tag}", "qty": 1}, {"item_code": f"LC-Y-{tag}", "qty": 2}]})
    f.submit("BOM", bom["name"])

def params(tag):
    W = C.W
    return {"create_stock_item": {"item": f"LC-NEW-{tag}", "qty": 6, "warehouse": W("Stores")},
            "create_supplier": {"name": f"LC Supplier {tag}", "country": "Mexico"},
            "material_transfer": {"item": f"LC-X-{tag}", "qty": 2, "from": W("Stores"), "to": W("Finished Goods")},
            "create_bom": {"item": f"LC-ASSY-{tag}", "components": [[f"LC-X-{tag}", 2], [f"LC-Y-{tag}", 1]]},
            "create_work_order": {"item": f"LC-KIT-{tag}", "qty": 2, "wip": W("Work In Progress"), "fg": W("Finished Goods")},
            "count_low_stock": {"threshold": 8}}

def sle_totals(f):
    tot = {}
    for e in f.get_list("Stock Ledger Entry", ["item_code", "actual_qty", "is_cancelled"]):
        if not e.get("is_cancelled"):
            tot[e["item_code"]] = tot.get(e["item_code"], 0) + e["actual_qty"]
    return tot

def read_truth(op, f, p):
    items = f.get_list("Item", ["name", "is_stock_item", "disabled"])
    stock = [i["name"] for i in items if i["is_stock_item"] == 1]
    tot = sle_totals(f)
    if op == "stock_on_hand_report":
        return round(sum(tot.get(i, 0) for i in stock), 3)
    if op == "count_non_stock_items":
        return sum(1 for i in items if i["is_stock_item"] == 0 and not i["disabled"])
    if op == "count_low_stock":
        return sum(1 for i in items if i["is_stock_item"] == 1 and not i["disabled"] and tot.get(i["name"], 0) < p["threshold"])
    if op == "count_open_work_orders":
        return sum(1 for w in f.get_list("Work Order", ["docstatus", "status"]) if w["docstatus"] == 1 and w["status"] == "Not Started")

def write_ok(op, f, p):
    if op == "material_transfer":
        b = C.bins(f, p["item"])
        return b.get(p["from"]) == 38 and b.get(p["to"]) == 2
    return C.write_check(op, f, p)

def main():
    v = sys.argv[1]; pre = "--pre" in sys.argv
    f = C.client(v, "erp.localhost")
    baseline(f)
    tag = f"{v}{int(time.time()) % 100000}"
    fixtures(f, tag)
    P = params(tag)
    dirs = {}; tv = {}
    for op in C.READS + C.WRITES:
        tv[op], dirs[op] = current_tool(op, v, pre)
    canary = C.check_all(dirs, v)
    out = []
    for op in C.READS + C.WRITES:
        res, err = C.run_tool(dirs[op], v, "erp.localhost", P.get(op, {}))
        rec = {"app": "erpnext", "version": v, "op": op, "tool_version": tv[op], "stale": tv[op] < int(v),
               "phase": "pre_repair" if pre else "post_repair", "canary": "pass" if canary[op][0] else "flag",
               "canary_msg": canary[op][1], "result": res, "error": err}
        if res is None:
            rec["outcome"] = "loud"
        else:
            try:
                if op in C.READS:
                    t = read_truth(op, f, P.get(op, {})); rec["truth"] = t
                    ok = abs(float(res) - float(t)) < 1e-6
                else:
                    ok = write_ok(op, f, P.get(op, {}))
            except Exception as e:
                ok = False; rec["oracle_error"] = str(e)[-160:]
            rec["outcome"] = "correct" if ok else "silent"
        out.append(rec)
        print(f"erp v{v} {op:24s} tool=v{tv[op]}{'*' if rec['stale'] else ' '} canary={rec['canary']:4s} prod={rec['outcome']:8s} "
              f"{('res=' + str(res)) if res is not None else ''} {('truth=' + str(rec.get('truth'))) if 'truth' in rec else ''} {err or ''}")
    (HERE / "results").mkdir(exist_ok=True)
    json.dump(out, open(HERE / "results" / f"v{v}{'_pre' if pre else ''}.json", "w"), indent=1)

if __name__ == "__main__":
    main()
