"""Frozen Odoo 18 unit-conversion tool on Odoo 18 and on the OpenUpgrade-migrated Odoo 19 databases.
Production: ou_mig18 (Odoo 18, :8070) and ou_mig19 (Odoo 19, :8072); canary: ou_can18 / ou_can19, a copy of
the pilot canary with one unit 'Canary sack' (10 kg), migrated by the same OpenUpgrade run.
Usage: python3 -I evaluate.py -> evaluation.json"""
import json, os, subprocess, xmlrpc.client
from pathlib import Path
HERE = Path(__file__).resolve().parent
ENVS = {"18": ("http://127.0.0.1:8070", "ou_mig18", "ou_can18"), "19": ("http://127.0.0.1:8072", "ou_mig19", "ou_can19")}
def run(url, db, p):
    env = dict(os.environ, ODOO_URL=url, ODOO_DB=db, ODOO_USER="admin", ODOO_PASSWORD="admin")
    pr = subprocess.run(["python3", str(HERE / "tool.py"), json.dumps(p)], env=env, capture_output=True, text=True)
    try:
        return json.loads(pr.stdout)["result"]
    except Exception:
        return "ERROR " + pr.stderr[-200:]
def contract(url, db):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, "admin", "admin", {})
    fg = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object").execute_kw(db, uid, "admin", "uom.uom", "fields_get", [], {"attributes": ["type"]})
    want = json.load(open(HERE / "contract.json"))["uom.uom"]
    return all(k in fg for k in want), sorted(k for k in fg if "factor" in k or k in ("category_id", "relative_uom_id"))
CASES = [({"qty": 7, "from": "Bag", "to": "kg"}, 175.0), ({"qty": 2500, "from": "g", "to": "kg"}, 2.5),
         ({"qty": 3, "from": "kg", "to": "g"}, 3000.0)]
res = {}
for v, (url, prod, can) in ENVS.items():
    ok, fields = contract(url, prod)
    r = {"contract_pass": ok, "uom_fields": fields, "production": [], "canary": None}
    for p, truth in CASES:
        got = run(url, prod, p)
        r["production"].append({"params": p, "truth": truth, "tool": got, "correct": got == truth})
    got = run(url, can, {"qty": 4, "from": "Canary sack", "to": "kg"})
    r["canary"] = {"expected": 40.0, "tool": got, "pass": got == 40.0}
    res[v] = r
    print(f"v{v}: contract {'pass' if ok else 'FAIL'} fields={fields} canary {'pass' if r['canary']['pass'] else 'FLAG'} ({got})")
    for c in r["production"]:
        print(f"    {c['params']} truth={c['truth']} tool={c['tool']} {'ok' if c['correct'] else 'SILENT WRONG'}")
(HERE / "evaluation.json").write_text(json.dumps(res, indent=1))
