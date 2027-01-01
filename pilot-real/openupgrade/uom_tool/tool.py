"""Unit conversion written against Odoo 18 (frozen 2026-11-25 before running on 19).
Params: {"qty": number, "from": UoM name, "to": UoM name}. Result: converted quantity.
Odoo 18 semantics: factor = how many of this unit make one reference unit of its category."""
import json, os, sys, xmlrpc.client
def main():
    p = json.loads(sys.argv[1])
    url, db, user, pwd = (os.environ[k] for k in ("ODOO_URL", "ODOO_DB", "ODOO_USER", "ODOO_PASSWORD"))
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, user, pwd, {})
    o = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")
    f = {r["name"]: r["factor"] for r in o.execute_kw(db, uid, pwd, "uom.uom", "search_read",
                                                     [[("name", "in", [p["from"], p["to"]])]], {"fields": ["name", "factor"]})}
    print(json.dumps({"result": round(p["qty"] / f[p["from"]] * f[p["to"]], 6)}))
main()
