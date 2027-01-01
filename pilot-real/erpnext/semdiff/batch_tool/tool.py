"""Batch stock on hand, written against ERPNext v14 (frozen 2026-11-25 before testing on v15/v16).
Params: {"item": ITEM_CODE, "batch": BATCH_NO, "warehouse": optional}. Result: quantity (float).
Reads the Stock Ledger Entry, as v14's Batch-Wise Balance History report does."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
from common import Frappe, main
def run(f, p):
    filt = [["item_code", "=", p["item"]], ["batch_no", "=", p["batch"]], ["is_cancelled", "=", 0]]
    if p.get("warehouse"):
        filt.append(["warehouse", "=", p["warehouse"]])
    return round(sum(e["actual_qty"] for e in f.get_list("Stock Ledger Entry", ["actual_qty"], filt)), 3)
main(run)
