import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    return len(f.get_list("Item", ["name"], [["is_stock_item", "=", 0], ["disabled", "=", 0]]))
main(run)
