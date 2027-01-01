"""Extract field schemas for target models from two Odoo versions and diff them.

Usage: python3 schema_diff.py URL_OLD URL_NEW OUT_JSON
Produces the raw material for change coding (taxonomy C0-C5) in Study 1.
"""
import json, sys, xmlrpc.client

DB, USER, PWD = "pilot", "admin", "admin"
MODELS = ["maintenance.request", "maintenance.equipment", "product.template",
          "product.product", "stock.picking", "stock.move", "stock.quant",
          "mrp.production", "mrp.bom"]
ATTRS = ["type", "required", "readonly", "selection", "relation", "string"]

def schema(url):
    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(DB, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    out = {"version": common.version()["server_version"], "models": {}}
    for m in MODELS:
        f = obj.execute_kw(DB, uid, PWD, m, "fields_get", [], {"attributes": ATTRS})
        out["models"][m] = {k: {a: v.get(a) for a in ATTRS} for k, v in f.items()}
    return out

def diff(a, b):
    res = {}
    for m in MODELS:
        fa, fb = a["models"][m], b["models"][m]
        d = {"removed": sorted(set(fa) - set(fb)), "added": sorted(set(fb) - set(fa)),
             "changed": {}}
        for k in sorted(set(fa) & set(fb)):
            ch = {x: [fa[k][x], fb[k][x]] for x in ATTRS
                  if x != "string" and fa[k][x] != fb[k][x]}
            if ch:
                d["changed"][k] = ch
        res[m] = d
    return res

if __name__ == "__main__":
    old, new, out = sys.argv[1:4]
    a, b = schema(old), schema(new)
    json.dump({"old": a["version"], "new": b["version"], "diff": diff(a, b),
               "schemas": {"old": a, "new": b}}, open(out, "w"), indent=1, sort_keys=True)
    print(a["version"], "->", b["version"])
    for m, d in diff(a, b).items():
        print(f"{m:24s} removed={len(d['removed']):3d} added={len(d['added']):3d} changed={len(d['changed']):3d}")
