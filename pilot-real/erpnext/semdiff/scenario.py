"""Business scenario run identically on every version (write-path differential).

Usage: python3 -I scenario.py VERSION SITE TAG  -> scenario_<site>_v<VERSION>_<TAG>.json
Creates, through the REST API only, with codes suffixed by TAG:
  batch-tracked item + material receipt (20) and material issue (5);
  serial-tracked item + material receipt (3);
  plain stock item + purchase receipt (10 @ 50) and delivery note (4 @ 80);
Each step records success or the error (a failing step is a loud write-path change).
"""
import json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
v, site, tag = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ.update(ERP_URL=f"http://127.0.0.1:81{v}", ERP_SITE=site, ERP_USER="Administrator", ERP_PASSWORD="admin")
from common import Frappe
f = Frappe()
W = lambda n: f"{n} - PC"
company = f.get_list("Company", ["name"])[0]["name"]
log = {"version": v, "site": site, "tag": tag, "steps": {}}

def step(name, fn):
    try:
        log["steps"][name] = {"ok": True, "result": fn()}
    except Exception as e:
        log["steps"][name] = {"ok": False, "error": str(e)[-400:]}

def item(code, **kw):
    if not f.get_list("Item", ["name"], [["item_code", "=", code]]):
        f.insert("Item", dict(item_code=code, item_name=code, item_group="Products", stock_uom="Nos",
                              is_stock_item=1, **kw))
    return code

def party(doctype, name, group_field, group, **extra):
    if not f.get_list(doctype, ["name"], [[doctype.lower() + "_name", "=", name]]):
        f.insert(doctype, dict({doctype.lower() + "_name": name, group_field: group}, **extra))
    return f.get_list(doctype, ["name"], [[doctype.lower() + "_name", "=", name]])[0]["name"]

BATCH, SER, PLAIN = f"SD-BATCH-{tag}", f"SD-SER-{tag}", f"SD-PLAIN-{tag}"

def receipt(code, qty, **row):
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Receipt", "purpose": "Material Receipt", "company": company,
                  "items": [dict(item_code=code, qty=qty, t_warehouse=W("Stores"), basic_rate=10, conversion_factor=1, **row)]})
    return f.submit("Stock Entry", se["name"])["name"]

step("batch_item", lambda: item(BATCH, has_batch_no=1, create_new_batch=1, batch_number_series=f"B{tag}-.####"))
step("batch_receipt", lambda: receipt(BATCH, 20))
def batch_issue():
    batches = [b["name"] for b in f.get_list("Batch", ["name"], [["item", "=", BATCH]])]
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Issue", "purpose": "Material Issue", "company": company,
                  "items": [{"item_code": BATCH, "qty": 5, "s_warehouse": W("Stores"), "batch_no": batches[0] if batches else None,
                             "conversion_factor": 1}]})
    return f.submit("Stock Entry", se["name"])["name"]
step("batch_issue", batch_issue)
step("serial_item", lambda: item(SER, has_serial_no=1, serial_no_series=f"S{tag}-.####"))
step("serial_receipt", lambda: receipt(SER, 3))
step("plain_item", lambda: item(PLAIN))
step("supplier", lambda: party("Supplier", f"SD Supplier {tag}", "supplier_group", "Raw Material"))
step("customer", lambda: party("Customer", f"SD Customer {tag}", "customer_group",
                               f.get_list("Customer Group", ["name"], [["is_group", "=", 0]])[0]["name"],
                               territory=f.get_list("Territory", ["name"], [["is_group", "=", 0]])[0]["name"]))
def purchase_receipt():
    pr = f.insert("Purchase Receipt", {"supplier": log["steps"]["supplier"]["result"], "company": company,
                  "set_warehouse": W("Stores"), "items": [{"item_code": PLAIN, "qty": 10, "rate": 50, "warehouse": W("Stores")}]})
    return f.submit("Purchase Receipt", pr["name"])["name"]
step("purchase_receipt", purchase_receipt)
def delivery_note():
    dn = f.insert("Delivery Note", {"customer": log["steps"]["customer"]["result"], "company": company,
                  "set_warehouse": W("Stores"), "items": [{"item_code": PLAIN, "qty": 4, "rate": 80, "warehouse": W("Stores")}]})
    return f.submit("Delivery Note", dn["name"])["name"]
step("delivery_note", delivery_note)
out = HERE / f"scenario_{site}_v{v}_{tag}.json"
out.write_text(json.dumps(log, indent=1))
print(json.dumps({k: (s["ok"], s.get("result") or s.get("error", "")[:160]) for k, s in log["steps"].items()}, indent=1))
