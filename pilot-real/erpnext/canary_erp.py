"""Canary for the ERPNext lifecycle study (site canary.localhost in each version's stack).

Business content (warehouses carry the company suffix ' - PC'):
  stock items CAN-A 10 (Stores), CAN-B 5 (Stores), CAN-X 20 (15 Stores + 5 Finished Goods),
  CAN-Y 30 (Stores), CAN-KIT 0 with a default BOM (CAN-X x1, CAN-Y x2), CAN-ASSY 0 (no BOM);
  non-stock items CAN-SVC1..3; work orders for CAN-KIT: one submitted (not started), one draft.
Reset = restore a MariaDB dump of the seeded canary database, then clear the site cache.
Expectations are written in business terms.
"""
import json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
IMG = {"14": "frappe/erpnext:v14.92.12", "15": "frappe/erpnext:v15.126.0", "16": "frappe/erpnext:v16.60.0"}
SITE = "canary.localhost"
EXPECT = {"stock_on_hand_report": 65.0, "count_non_stock_items": 3, "count_low_stock": 3,
          "count_open_work_orders": 1}
W = lambda n: f"{n} - PC"
PARAMS = {
    "create_stock_item": {"item": "CAN-NEW", "qty": 7, "warehouse": W("Stores")},
    "create_supplier": {"name": "Canary Supplier", "country": "Belgium"},
    "material_transfer": {"item": "CAN-A", "qty": 4, "from": W("Stores"), "to": W("Finished Goods")},
    "create_bom": {"item": "CAN-ASSY", "components": [["CAN-X", 2], ["CAN-Y", 1]]},
    "create_work_order": {"item": "CAN-KIT", "qty": 3, "wip": W("Work In Progress"), "fg": W("Finished Goods")},
    "count_low_stock": {"threshold": 8},
}
READS = ["stock_on_hand_report", "count_non_stock_items", "count_low_stock", "count_open_work_orders"]
WRITES = ["create_stock_item", "create_supplier", "material_transfer", "create_bom", "create_work_order"]

def url(v): return f"http://127.0.0.1:81{v}"

def client(v, site=SITE):
    os.environ.update(ERP_URL=url(v), ERP_SITE=site, ERP_USER="Administrator", ERP_PASSWORD="admin")
    from common import Frappe
    return Frappe()

def _env(v):
    env = dict(os.environ, ERP_IMAGE=IMG[v], ERP_PORT=f"81{v}")
    if v == "16":
        env["DB_IMAGE"] = "mariadb:11.8"
    return env

DUMP = {"14": "mysqldump", "15": "mysqldump", "16": "mariadb-dump"}
CLI = {"14": "mysql", "15": "mysql", "16": "mariadb"}

def compose(v, *args, capture=True):
    env = _env(v)
    return subprocess.run(["docker", "compose", "-p", f"erp{v}", *args], cwd=HERE, env=env,
                          capture_output=capture, text=True, check=True).stdout

def db_name(v):
    cfg = compose(v, "exec", "-T", "backend", "cat", f"sites/{SITE}/site_config.json")
    return json.loads(cfg)["db_name"]

def receipt(f, item, qty, wh):
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Receipt", "purpose": "Material Receipt",
                  "items": [{"item_code": item, "qty": qty, "t_warehouse": wh, "basic_rate": 10, "conversion_factor": 1}]})
    f.submit("Stock Entry", se["name"])

def seed(v):
    f = client(v)
    if f.get_list("Item", ["name"], [["item_code", "like", "CAN-%"]]):
        return "already seeded"
    item = lambda code, stock=1: f.insert("Item", {"item_code": code, "item_name": code, "item_group": "Products",
                                                   "stock_uom": "Nos", "is_stock_item": stock})
    for c in ["CAN-A", "CAN-B", "CAN-X", "CAN-Y", "CAN-KIT", "CAN-ASSY"]:
        item(c)
    for c in ["CAN-SVC1", "CAN-SVC2", "CAN-SVC3"]:
        item(c, 0)
    receipt(f, "CAN-A", 10, W("Stores")); receipt(f, "CAN-B", 5, W("Stores"))
    receipt(f, "CAN-X", 15, W("Stores")); receipt(f, "CAN-X", 5, W("Finished Goods"))
    receipt(f, "CAN-Y", 30, W("Stores"))
    bom = f.insert("BOM", {"item": "CAN-KIT", "quantity": 1, "is_active": 1, "is_default": 1,
                   "items": [{"item_code": "CAN-X", "qty": 1}, {"item_code": "CAN-Y", "qty": 2}]})
    f.submit("BOM", bom["name"])
    wo = dict(production_item="CAN-KIT", bom_no=bom["name"], qty=1, wip_warehouse=W("Work In Progress"),
              fg_warehouse=W("Finished Goods"))
    f.submit("Work Order", f.insert("Work Order", wo)["name"])
    f.insert("Work Order", wo)
    dump(v)
    return "seeded"

def dump(v):
    db = db_name(v)
    out = compose(v, "exec", "-T", "db", DUMP[v], "-uroot", "-padmin", "--single-transaction", db)
    (HERE / f"canary_v{v}.sql").write_text(out)

def reset(v):
    db = db_name(v)
    sql = (HERE / f"canary_v{v}.sql").read_text()
    env = _env(v)
    subprocess.run(["docker", "compose", "-p", f"erp{v}", "exec", "-T", "db", CLI[v], "-uroot", "-padmin", db],
                   cwd=HERE, env=env, input=sql, text=True, check=True, capture_output=True)
    compose(v, "exec", "-T", "backend", "bench", "--site", SITE, "clear-cache")

def bins(f, item):
    return {b["warehouse"]: b["actual_qty"] for b in f.get_list("Bin", ["warehouse", "actual_qty"], [["item_code", "=", item]])}

def write_check(op, f, p):
    if op == "create_stock_item":
        it = f.get_list("Item", ["is_stock_item"], [["item_code", "=", p["item"]]])
        return len(it) == 1 and it[0]["is_stock_item"] == 1 and bins(f, p["item"]).get(p["warehouse"]) == p["qty"]
    if op == "create_supplier":
        s = f.get_list("Supplier", ["country"], [["supplier_name", "=", p["name"]]])
        return len(s) == 1 and s[0]["country"] == p["country"]
    if op == "material_transfer":
        b = bins(f, p["item"])
        return b.get(p["from"]) == 6 and b.get(p["to"]) == 4
    if op == "create_bom":
        boms = f.get_list("BOM", ["name"], [["item", "=", p["item"]], ["docstatus", "=", 1], ["is_default", "=", 1]])
        if len(boms) != 1: return False
        lines = sorted((l["item_code"], l["qty"]) for l in f.get_doc("BOM", boms[0]["name"])["items"])
        return lines == sorted((c, float(q)) for c, q in p["components"])
    if op == "create_work_order":
        wos = f.get_list("Work Order", ["name", "qty", "docstatus"], [["production_item", "=", p["item"]], ["qty", "=", p["qty"]]])
        return len(wos) == 1 and wos[0]["docstatus"] == 1
    raise KeyError(op)

def run_tool(tdir, v, site, params):
    env = dict(os.environ, ERP_URL=url(v), ERP_SITE=site, ERP_USER="Administrator", ERP_PASSWORD="admin")
    pr = subprocess.run(["python3", "tool.py", json.dumps(params)], cwd=tdir, env=env, capture_output=True, text=True, timeout=300)
    try:
        return json.loads(pr.stdout.strip().splitlines()[-1])["result"], None
    except Exception:
        return None, (pr.stderr.strip().splitlines() or ["?"])[-1][-200:]

def check_all(tool_dirs, v):
    """One reset, then reads (pristine data), then writes (each on its own records)."""
    reset(v)
    f = client(v)
    out = {}
    for op in READS + WRITES:
        if op not in tool_dirs:
            continue
        p = PARAMS.get(op, {})
        res, err = run_tool(tool_dirs[op], v, SITE, p)
        if res is None:
            out[op] = (False, f"tool error: {err}"); continue
        if op in EXPECT:
            try:
                ok = abs(float(res) - EXPECT[op]) < 1e-6
            except (TypeError, ValueError):
                ok = False
            out[op] = (ok, f"returned {res}, expected {EXPECT[op]}")
        else:
            try:
                ok = write_check(op, f, p)
            except Exception as e:
                ok = False
            out[op] = (ok, "effect as expected" if ok else "effect not as expected")
    return out
