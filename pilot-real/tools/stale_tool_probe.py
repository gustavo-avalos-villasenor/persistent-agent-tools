"""Run v17-authored deterministic operations unchanged against Odoo 17 and 18.

Each probe is a fixed tool written against the 17 contract. The outcome on 18
is classified as ok / loud (exception surfaced) / silent (returns without error
but the result differs from the semantically equivalent ground truth).
Usage: python3 stale_tool_probe.py OUT_JSON
"""
import json, sys, xmlrpc.client, time

DB, USER, PWD = "pilot", "admin", "admin"
URLS = {"17": "http://127.0.0.1:8069", "18": "http://127.0.0.1:8070"}

def conn(url):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(DB, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: obj.execute_kw(DB, uid, PWD, m, meth, list(a), kw)

TAG = f"probe-{int(time.time())}"

# --- tools authored against the Odoo 17 contract -------------------------
def t_maintenance_request(x):
    eq = x("maintenance.equipment", "search", [], limit=1)[0]
    rid = x("maintenance.request", "create", {"name": f"{TAG} bearing noise", "equipment_id": eq,
                                             "maintenance_type": "corrective", "priority": "2"})
    return x("maintenance.request", "read", [rid], fields=["equipment_id", "maintenance_type", "priority"])[0]["maintenance_type"]

def t_create_storable_detailed(x):
    pid = x("product.template", "create", {"name": f"{TAG} bearing A", "detailed_type": "product"})
    return pid

def t_create_storable_type(x):
    pid = x("product.template", "create", {"name": f"{TAG} bearing B", "type": "product"})
    return pid

def t_count_storable(x):
    # "How many storable SKUs do we stock?" -- v17 domain
    return x("product.template", "search_count", [("type", "=", "product")])

def t_stock_report(x):
    # "On-hand quantity across storable products" -- v17 domain on quants
    qs = x("stock.quant", "search_read", [("product_id.type", "=", "product"),
                                         ("location_id.usage", "=", "internal")], fields=["quantity"])
    return round(sum(q["quantity"] for q in qs), 3)

def t_mark_favorite(x):
    pid = x("product.template", "search", [], limit=1)[0]
    x("product.template", "write", [pid], {"priority": "1"})
    return pid

# --- semantically equivalent ground truth, written per version ------------
def gt_count_storable(x, v):
    dom = [("type", "=", "product")] if v == "17" else [("is_storable", "=", True)]
    return x("product.template", "search_count", dom)

def gt_stock_report(x, v):
    dom = [("product_id.type", "=", "product")] if v == "17" else [("product_id.is_storable", "=", True)]
    qs = x("stock.quant", "search_read", dom + [("location_id.usage", "=", "internal")], fields=["quantity"])
    return round(sum(q["quantity"] for q in qs), 3)

PROBES = [("maintenance_request", t_maintenance_request, None),
          ("create_storable_detailed_type", t_create_storable_detailed, None),
          ("create_storable_type_product", t_create_storable_type, None),
          ("count_storable_products", t_count_storable, gt_count_storable),
          ("stock_on_hand_report", t_stock_report, gt_stock_report),
          ("mark_favorite_priority", t_mark_favorite, None)]

def run():
    res = []
    for v, url in URLS.items():
        x = conn(url)
        for name, tool, gt in PROBES:
            r = {"version": v, "probe": name}
            try:
                out = tool(x)
                r["result"] = out
                if gt is not None:
                    r["ground_truth"] = gt(x, v)
                    r["outcome"] = "ok" if out == r["ground_truth"] else "silent"
                else:
                    r["outcome"] = "ok"
            except xmlrpc.client.Fault as e:
                r["outcome"] = "loud"
                r["error"] = e.faultString.strip().splitlines()[-1][:240]
            res.append(r)
    return res

if __name__ == "__main__":
    res = run()
    json.dump({"tag": TAG, "results": res}, open(sys.argv[1], "w"), indent=1)
    for r in res:
        extra = r.get("error") or f"result={r.get('result')} gt={r.get('ground_truth', '-')}"
        print(f"v{r['version']}  {r['probe']:32s} {r['outcome']:7s} {extra}")
