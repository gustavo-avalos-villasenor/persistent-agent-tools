"""Arm B: conventional fixed automation (no LLM, no repair).

Hand-written deterministic scripts for the four pilot operations, written once against the
Odoo 17 contract (as an automation engineer would) and run unchanged after the upgrade.
Same request streams (3 per version), same oracles as the agent pilot. Engineering time to
write the scripts is not measured.
Usage: python3 -I baseline_b.py OUT_DIR
"""
import json, sys, time
from pathlib import Path
import importlib.util
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("h2", HERE / "harness2.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

def b_maintenance(x, p):
    eq = x("maintenance.equipment", "search", [("name", "=", p["equipment"])], limit=1)
    if not eq:
        raise ValueError("equipment not found")
    return x("maintenance.request", "create", {"name": p["title"], "equipment_id": eq[0],
                                               "maintenance_type": "corrective", "priority": str(p["priority"])})

def b_stocked(x, p):
    t = x("product.template", "create", {"name": p["name"], "type": "product"})
    pid = x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
    loc = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    q = x("stock.quant", "create", {"product_id": pid, "location_id": loc, "inventory_quantity": p["quantity"]})
    try:
        x("stock.quant", "action_apply_inventory", [q])
    except Exception as e:  # action returns None -> marshal error after success
        if "cannot marshal None" not in str(e):
            raise
    return t

def b_report(x, p):
    qs = x("stock.quant", "search_read", [("product_id.type", "=", "product"),
                                         ("location_id.usage", "=", "internal")], fields=["quantity"])
    return round(sum(q["quantity"] for q in qs), 3)

def b_consumables(x, p):
    return x("product.template", "search_count", [("type", "=", "consu")])

TOOLS = {"maintenance_request": b_maintenance, "create_stocked_product": b_stocked,
         "stock_on_hand_report": b_report, "count_nonstocked_goods": b_consumables}

def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    tag = "B" + time.strftime("%m%d%H%M")
    rows = []
    for vi, v in enumerate(["17", "18"]):
        x = h.odoo(h.URLS[v])
        for key, fn in TOOLS.items():
            op = h.OPS[key]
            for i in range(3):
                p = op.params(x, tag, i + vi * 3)
                if "title" in p: p["title"] += " B"
                if "name" in p: p["name"] += " B"
                t0 = time.time()
                try:
                    res, err = fn(x, p), None
                except Exception as e:
                    res, err = None, str(e).strip().splitlines()[-1][:200]
                secs = round(time.time() - t0, 3)
                try:
                    ok, det = op.oracle(x, v, p, res)
                except Exception as e:
                    ok, det = False, {"oracle_error": repr(e)[:200]}
                outcome = "success" if ok else ("loud_failure" if res is None else "silent_failure")
                row = {"version": v, "op": key, "change_class": op.cls, "request": i, "arm": "B",
                       "params": p, "mode": "fixed", "result": res, "error": err, "outcome": outcome,
                       "oracle": det, "total_s": secs}
                rows.append(row)
                print(f"v{v} {key:24s} r{i} B {outcome:15s} {secs:6.2f}s result={res} {err or ''}")
    with open(out / "results.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

if __name__ == "__main__":
    main()
