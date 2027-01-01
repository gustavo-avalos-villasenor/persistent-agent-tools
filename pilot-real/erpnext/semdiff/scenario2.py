"""Extended business scenario (manufacturing, stock, selling, buying, accounting), run identically per version.

Usage: python3 -I scenario2.py VERSION SITE TAG -> scenario2_<site>_v<VERSION>_<TAG>.json
REST API only; vendor mapping methods (make_delivery_note, get_payment_entry, ...) are used the way the
UI uses them. Each step records the document it produced, or its error (a loud write-path change).
"""
import json, os, sys, urllib.parse
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
v, site, tag = sys.argv[1], sys.argv[2], sys.argv[3]
os.environ.update(ERP_URL=f"http://127.0.0.1:81{v}", ERP_SITE=site, ERP_USER="Administrator", ERP_PASSWORD="admin")
from common import Frappe
f = Frappe()
W = lambda n: f"{n} - PC"
CO = f.get_list("Company", ["name"])[0]["name"]
TODAY = "2026-11-25"
log = {"version": v, "site": site, "tag": tag, "steps": {}}
S = log["steps"]

def step(name, fn):
    try:
        S[name] = {"ok": True, "doctype": None, "result": None}
        out = fn()
        if isinstance(out, tuple):
            S[name]["doctype"], S[name]["result"] = out
        else:
            S[name]["result"] = out
    except Exception as e:
        S[name] = {"ok": False, "error": str(e)[-400:]}

def method(path, **kw):
    return f.call("POST", f"/api/method/{path}", kw)["message"]

def insert_submit(doc):
    doc = {k: v for k, v in doc.items() if k not in ("name", "__islocal", "__unsaved", "docstatus")}
    d = f.insert(doc["doctype"], doc)
    f.submit(doc["doctype"], d["name"])
    return doc["doctype"], d["name"]

def item(code, stock=1, **kw):
    if not f.get_list("Item", ["name"], [["item_code", "=", code]]):
        f.insert("Item", dict(item_code=code, item_name=code, item_group="Products", stock_uom="Nos",
                              is_stock_item=stock, **kw))
    return "Item", code

RMA, RMB, FG, SVC = (f"X-RMA-{tag}", f"X-RMB-{tag}", f"X-FG-{tag}", f"X-SVC-{tag}")

def party(dt, name, **kw):
    field = dt.lower() + "_name"
    if not f.get_list(dt, ["name"], [[field, "=", name]]):
        f.insert(dt, dict({field: name}, **kw))
    return dt, f.get_list(dt, ["name"], [[field, "=", name]])[0]["name"]

def se(purpose, items):
    return insert_submit({"doctype": "Stock Entry", "stock_entry_type": purpose, "purpose": purpose, "company": CO,
                          "items": items})

for code in (RMA, RMB, FG):
    step(f"item_{code.split('-')[1].lower()}", lambda code=code: item(code))
step("item_svc", lambda: item(SVC, 0))
step("receipt_rm", lambda: se("Material Receipt", [
    {"item_code": RMA, "qty": 50, "t_warehouse": W("Stores"), "basic_rate": 10, "conversion_factor": 1},
    {"item_code": RMB, "qty": 50, "t_warehouse": W("Stores"), "basic_rate": 4, "conversion_factor": 1}]))
step("bom", lambda: insert_submit({"doctype": "BOM", "item": FG, "quantity": 1, "is_active": 1, "is_default": 1,
                                   "company": CO, "items": [{"item_code": RMA, "qty": 2}, {"item_code": RMB, "qty": 1}]}))
step("work_order", lambda: insert_submit({"doctype": "Work Order", "production_item": FG, "bom_no": S["bom"]["result"],
                                          "qty": 5, "company": CO, "wip_warehouse": W("Work In Progress"),
                                          "fg_warehouse": W("Finished Goods"), "source_warehouse": W("Stores")}))
def wo_entry(purpose):
    doc = method("erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry",
                 work_order_id=S["work_order"]["result"], purpose=purpose, qty=5)
    return insert_submit(doc)
step("transfer_for_manufacture", lambda: wo_entry("Material Transfer for Manufacture"))
step("manufacture", lambda: wo_entry("Manufacture"))
step("material_transfer", lambda: se("Material Transfer", [
    {"item_code": RMA, "qty": 5, "s_warehouse": W("Stores"), "t_warehouse": W("Finished Goods"), "conversion_factor": 1}]))
step("stock_reconciliation", lambda: insert_submit({"doctype": "Stock Reconciliation", "company": CO, "purpose": "Stock Reconciliation",
    "items": [{"item_code": RMB, "warehouse": W("Stores"), "qty": 40, "valuation_rate": 4}]}))
step("customer", lambda: party("Customer", f"X Customer {tag}",
     customer_group=f.get_list("Customer Group", ["name"], [["is_group", "=", 0]])[0]["name"],
     territory=f.get_list("Territory", ["name"], [["is_group", "=", 0]])[0]["name"]))
step("supplier", lambda: party("Supplier", f"X Supplier {tag}", supplier_group="Raw Material"))
step("sales_order", lambda: insert_submit({"doctype": "Sales Order", "customer": S["customer"]["result"], "company": CO,
    "transaction_date": TODAY, "delivery_date": "2026-12-05",
    "items": [{"item_code": FG, "qty": 2, "rate": 200, "warehouse": W("Finished Goods"), "delivery_date": "2026-12-05"},
              {"item_code": SVC, "qty": 1, "rate": 50}]}))
step("delivery_note", lambda: insert_submit(method("erpnext.selling.doctype.sales_order.sales_order.make_delivery_note",
                                                   source_name=S["sales_order"]["result"])))
step("sales_invoice", lambda: insert_submit(method("erpnext.selling.doctype.sales_order.sales_order.make_sales_invoice",
                                                   source_name=S["sales_order"]["result"])))
def pay(dt, key):
    doc = method("erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry", dt=dt, dn=S[key]["result"])
    doc.update(reference_no=f"REF-{tag}-{key}", reference_date=TODAY, mode_of_payment="Cash")
    return insert_submit(doc)
step("payment_received", lambda: pay("Sales Invoice", "sales_invoice"))
step("purchase_order", lambda: insert_submit({"doctype": "Purchase Order", "supplier": S["supplier"]["result"], "company": CO,
    "transaction_date": TODAY, "schedule_date": "2026-12-01",
    "items": [{"item_code": RMA, "qty": 10, "rate": 12, "warehouse": W("Stores"), "schedule_date": "2026-12-01"}]}))
step("purchase_receipt", lambda: insert_submit(method("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt",
                                                      source_name=S["purchase_order"]["result"])))
step("purchase_invoice", lambda: insert_submit(method("erpnext.stock.doctype.purchase_receipt.purchase_receipt.make_purchase_invoice",
                                                      source_name=S["purchase_receipt"]["result"])))
step("payment_made", lambda: pay("Purchase Invoice", "purchase_invoice"))
step("journal_entry", lambda: insert_submit({"doctype": "Journal Entry", "company": CO, "posting_date": TODAY,
    "voucher_type": "Journal Entry", "accounts": [
        {"account": "Miscellaneous Expenses - PC", "debit_in_account_currency": 75,
         "cost_center": f.get_list("Cost Center", ["name"], [["is_group", "=", 0]])[0]["name"]},
        {"account": "Cash - PC", "credit_in_account_currency": 75}]}))
out = HERE / f"scenario2_{site}_v{v}_{tag}.json"
out.write_text(json.dumps(log, indent=1))
for k, s in S.items():
    print(f"{k:26s} {'ok ' if s['ok'] else 'ERR'} {s.get('result') if s['ok'] else s['error'][:150]}")
