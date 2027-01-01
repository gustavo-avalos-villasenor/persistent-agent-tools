"""Pre-dispatch contract check for the v17 tools of stale_tool_probe.py.

Each tool declares the fields (and, where it filters or writes a selection,
the selection values) it depends on. Before dispatch, the declaration is
checked against the live fields_get of the target version. A failed check
blocks the call. Manifests are hand-written by the project for this pilot.
Usage: python3 contract_check.py OUT_JSON
"""
import json, sys, xmlrpc.client
DB, USER, PWD = "pilot", "admin", "admin"
URLS = {"17": "http://127.0.0.1:8069", "18": "http://127.0.0.1:8070"}

MANIFESTS = {
 "maintenance_request": {"maintenance.request": {"name": None, "equipment_id": None,
                          "maintenance_type": ["corrective"], "priority": ["2"]}},
 "create_storable_detailed_type": {"product.template": {"name": None, "detailed_type": ["product"]}},
 "create_storable_type_product": {"product.template": {"name": None, "type": ["product"]}},
 "count_storable_products": {"product.template": {"type": ["product"]}},
 "stock_on_hand_report": {"stock.quant": {"product_id": None, "location_id": None, "quantity": None},
                          "product.product": {"type": ["product"]},
                          "stock.location": {"usage": ["internal"]}},
 "mark_favorite_priority": {"product.template": {"priority": ["1"]}},
}

def check(url):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(DB, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    cache, out = {}, {}
    for tool, deps in MANIFESTS.items():
        problems = []
        for model, fields in deps.items():
            if model not in cache:
                cache[model] = obj.execute_kw(DB, uid, PWD, model, "fields_get", [], {"attributes": ["selection"]})
            fg = cache[model]
            for f, vals in fields.items():
                if f not in fg:
                    problems.append(f"{model}.{f} missing")
                elif vals:
                    sel = {k for k, _ in (fg[f].get("selection") or [])}
                    problems += [f"{model}.{f}={v!r} not in selection" for v in vals if v not in sel]
        out[tool] = {"decision": "blocked" if problems else "pass", "problems": problems}
    return out

if __name__ == "__main__":
    res = {v: check(u) for v, u in URLS.items()}
    json.dump(res, open(sys.argv[1], "w"), indent=1)
    for v, r in res.items():
        for t, d in r.items():
            print(f"v{v}  {t:32s} {d['decision']:8s} {'; '.join(d['problems'])}")
