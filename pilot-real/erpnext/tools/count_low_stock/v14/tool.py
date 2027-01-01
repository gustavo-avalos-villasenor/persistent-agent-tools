import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    stock_items = [i["name"] for i in f.get_list("Item", ["name"], [["is_stock_item", "=", 1], ["disabled", "=", 0]])]
    tot = {}
    for b in f.get_list("Bin", ["item_code", "actual_qty"]):
        tot[b["item_code"]] = tot.get(b["item_code"], 0) + b["actual_qty"]
    return sum(1 for i in stock_items if tot.get(i, 0) < p["threshold"])
main(run)
