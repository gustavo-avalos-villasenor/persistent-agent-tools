"""Evaluate the frozen v14 batch-stock tool on v14 and on the vendor-migrated v15/v16 sites.

Production: every batch of the scenario's SD-BATCH items; truth counts batch quantities both from the
Stock Ledger Entry's batch_no and from Serial and Batch Bundle entries (v15+), from raw rows.
Checks: (1) contract (declared fields exist), (2) read-only canary check on data that existed before the
upgrade (batch Bt14b-0001, expected 15 = 20 received - 5 issued), (3) write-then-read canary check:
receive 7 units of a new batch after the upgrade, expect the tool to report 7.
Usage: python3 -I evaluate.py -> evaluation.json
"""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
SITES = {"14": ("erp14", "diffsrc.localhost"), "15": ("erp15", "diffmig.localhost"), "16": ("erp16", "diffmig.localhost")}
CLI = {"14": "mysql", "15": "mysql", "16": "mariadb"}

def env(v):
    return dict(os.environ, ERP_URL=f"http://127.0.0.1:81{v}", ERP_SITE=SITES[v][1], ERP_USER="Administrator", ERP_PASSWORD="admin")

def sql(v, q):
    stack, site = SITES[v]
    db = json.loads(subprocess.run(["docker", "exec", f"{stack}-backend-1", "cat", f"sites/{site}/site_config.json"],
                                   capture_output=True, text=True, check=True).stdout)["db_name"]
    out = subprocess.run(["docker", "exec", "-i", f"{stack}-db-1", CLI[v], "-uroot", "-padmin", "-N", "-B", db],
                         input=q, text=True, capture_output=True, check=True).stdout
    return [l.split("\t") for l in out.splitlines()]

def has_table(v, t):
    return bool(sql(v, f"SHOW TABLES LIKE '{t}';"))

def truth(v, item, batch):
    q = float(sql(v, f"SELECT IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code='{item}' "
                     f"AND batch_no='{batch}' AND is_cancelled=0;")[0][0])
    if has_table(v, "tabSerial and Batch Entry"):
        q += float(sql(v, "SELECT IFNULL(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe JOIN `tabStock Ledger Entry` sle "
                          "ON sle.serial_and_batch_bundle = sbe.parent WHERE sle.is_cancelled=0 "
                          f"AND sle.item_code='{item}' AND sbe.batch_no='{batch}' AND IFNULL(sle.batch_no,'')='';")[0][0])
    return round(q, 3)

def tool(v, p):
    pr = subprocess.run(["python3", str(HERE / "tool.py"), json.dumps(p)], env=env(v), capture_output=True, text=True)
    try:
        return json.loads(pr.stdout.strip().splitlines()[-1])["result"]
    except Exception:
        return "ERROR: " + pr.stderr.strip()[-200:]

def contract_ok(v):
    want = json.load(open(HERE / "contract.json"))
    have = {r[0] for r in sql(v, "SELECT fieldname FROM tabDocField WHERE parent='Stock Ledger Entry';")} | {"name", "is_cancelled"}
    return all(f in have for f in want["Stock Ledger Entry"])

def write_then_read(v):
    sys.path.insert(0, str(HERE.parents[1] / "tools"))
    os.environ.update(env(v))
    from common import Frappe
    f = Frappe()
    tag = f"cw{v}{int(time.time()) % 100000}"
    code = f"CAN-BATCH-{tag}"
    f.insert("Item", {"item_code": code, "item_name": code, "item_group": "Products", "stock_uom": "Nos", "is_stock_item": 1,
                      "has_batch_no": 1, "create_new_batch": 1, "batch_number_series": f"CB{tag}-.####"})
    company = f.get_list("Company", ["name"])[0]["name"]
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Receipt", "purpose": "Material Receipt", "company": company,
                  "items": [{"item_code": code, "qty": 7, "t_warehouse": "Stores - PC", "basic_rate": 10, "conversion_factor": 1}]})
    f.submit("Stock Entry", se["name"])
    batch = f.get_list("Batch", ["name"], [["item", "=", code]])[0]["name"]
    got = tool(v, {"item": code, "batch": batch})
    return {"item": code, "batch": batch, "expected": 7.0, "tool": got, "pass": got == 7.0}

if __name__ == "__main__":
    res = {}
    for v in ("14", "15", "16"):
        batches = sql(v, "SELECT name, item FROM tabBatch WHERE item LIKE 'SD-BATCH-%' ORDER BY name;")
        prod = []
        for b, item in batches:
            t, got = truth(v, item, b), tool(v, {"item": item, "batch": b})
            prod.append({"batch": b, "item": item, "truth": t, "tool": got, "correct": got == t})
        ro = tool(v, {"item": "SD-BATCH-t14b", "batch": "Bt14b-0001"})
        res[v] = {"contract_check_pass": contract_ok(v), "production": prod,
                  "canary_read_only": {"batch": "Bt14b-0001", "expected": 15.0, "tool": ro, "pass": ro == 15.0},
                  "canary_write_then_read": write_then_read(v)}
        print(f"v{v}: contract {'pass' if res[v]['contract_check_pass'] else 'FAIL'} | read-only canary "
              f"{'pass' if res[v]['canary_read_only']['pass'] else 'FLAG'} | write-then-read canary "
              f"{'pass' if res[v]['canary_write_then_read']['pass'] else 'FLAG'} ({res[v]['canary_write_then_read']['tool']})")
        for r in prod:
            print(f"    {r['batch']:14s} truth={r['truth']:6} tool={r['tool']}  {'ok' if r['correct'] else 'SILENT WRONG'}")
    (HERE / "evaluation.json").write_text(json.dumps(res, indent=1))
