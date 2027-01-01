import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    stock_items = {i["name"] for i in f.get_list("Item", ["name"], [["is_stock_item", "=", 1]])}
    bins = f.get_list("Bin", ["item_code", "actual_qty"])
    return round(sum(b["actual_qty"] for b in bins if b["item_code"] in stock_items), 3)
main(run)
