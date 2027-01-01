"""Independent production oracles for the frozen Odoo-15 tools run on Odoo 16 (written after
the freeze). Each oracle recomputes the business answer by reading raw records, not by
reusing the tools' queries. Usage: python3 -I blind16_eval.py"""
import json, xmlrpc.client
U = "http://127.0.0.1:8071"
c = xmlrpc.client.ServerProxy(U + "/xmlrpc/2/common"); uid = c.authenticate("pilot", "admin", "admin", {})
o = xmlrpc.client.ServerProxy(U + "/xmlrpc/2/object")
x = lambda m, meth, *a, **k: o.execute_kw("pilot", uid, "admin", m, meth, list(a), k)
raw = json.load(open("blind16_raw.json"))
res = lambda op: json.loads(raw[op]["prod_output"])["result"] if raw[op]["prod_output"].startswith("{") else None
ev = {}
# stock on hand: per-product qty_available over all storable variants
prods = x("product.product", "search_read", [], fields=["detailed_type", "qty_available"])
ev["stock_on_hand_report"] = (res("stock_on_hand_report"), round(sum(p["qty_available"] for p in prods if p["detailed_type"] == "product"), 3))
tmpls = x("product.template", "search_read", [], fields=["detailed_type", "uom_id", "uom_po_id"])
ev["count_nonstocked_goods"] = (res("count_nonstocked_goods"), sum(t["detailed_type"] == "consu" for t in tmpls))
ev["count_purchase_uom_differs"] = (res("count_purchase_uom_differs"),
    sum(1 for t in tmpls if t["detailed_type"] != "service" and t["uom_id"][0] != t["uom_po_id"][0]))
stages = {s["id"]: s["done"] for s in x("maintenance.stage", "search_read", [], fields=["done"])}
reqs = x("maintenance.request", "search_read", [], fields=["id", "stage_id", "archive"])
# the maintenance_request tool ran after the count (see run order) -> exclude the record it created
later = {res("maintenance_request")}
ev["count_open_maintenance"] = (res("count_open_maintenance"), sum(1 for r in reqs if r["id"] not in later and not r["archive"] and not stages[r["stage_id"][0]]))
r = x("maintenance.request", "read", [res("maintenance_request")], fields=["equipment_id", "priority", "maintenance_type", "name"])[0]
ev["maintenance_request"] = (r["name"], r["equipment_id"][1].startswith("Hydraulic Press P-101") and r["priority"] == "1" and r["maintenance_type"] == "corrective")
pp = x("product.product", "search_read", [("product_tmpl_id", "=", res("create_stocked_product"))], fields=["qty_available", "detailed_type"])[0]
ev["create_stocked_product"] = (pp, pp["qty_available"] == 3 and pp["detailed_type"] == "product")
v = x("res.partner", "read", [res("create_vendor")], fields=["country_id", "category_id", "is_company"])[0]
ev["create_vendor"] = (v["country_id"][1], v["is_company"] and "Mexico" in v["country_id"][1] and len(v["category_id"]) == 1)
ev["internal_transfer"] = (raw["internal_transfer"]["prod_output"][-120:], False)
out = {}
for op, (got, truth) in ev.items():
    correct = (got == truth) if not isinstance(truth, bool) else truth
    out[op] = {"canary": "pass" if raw[op]["canary_ok"] else "flag", "prod_correct": bool(correct), "got": str(got)[:80], "truth": str(truth)[:80]}
    print(f"{op:28s} canary={out[op]['canary']:5s} production={'correct' if correct else 'WRONG'}  got={str(got)[:40]} truth={str(truth)[:40]}")
json.dump(out, open("blind16_eval.json", "w"), indent=1)
