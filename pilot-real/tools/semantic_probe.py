"""C5 probe: a v17 tool counting consumable (non-stocked) goods via type='consu'.

In 17, 'consu' means non-stocked consumable; in 18, 'consu' means any goods,
and stocked goods are 'consu' + is_storable. The selection value still exists,
so a schema-level contract check passes; the result changes meaning.
Usage: python3 semantic_probe.py OUT_JSON
"""
import json, sys, xmlrpc.client
DB, USER, PWD = "pilot", "admin", "admin"
URLS = {"17": "http://127.0.0.1:8069", "18": "http://127.0.0.1:8070"}
res = {}
for v, url in URLS.items():
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(DB, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    x = lambda m, meth, *a, **kw: obj.execute_kw(DB, uid, PWD, m, meth, list(a), kw)
    sel = {k for k, _ in x("product.template", "fields_get", ["type"], attributes=["selection"])["type"]["selection"]}
    tool = x("product.template", "search_count", [("type", "=", "consu")])
    gt = tool if v == "17" else x("product.template", "search_count", [("type", "=", "consu"), ("is_storable", "=", False)])
    res[v] = {"contract_check": "pass" if "consu" in sel else "blocked", "tool_result": tool,
              "ground_truth": gt, "outcome": "ok" if tool == gt else "silent"}
    print(f"v{v} contract={res[v]['contract_check']} tool={tool} ground_truth={gt} -> {res[v]['outcome']}")
json.dump(res, open(sys.argv[1], "w"), indent=1)
