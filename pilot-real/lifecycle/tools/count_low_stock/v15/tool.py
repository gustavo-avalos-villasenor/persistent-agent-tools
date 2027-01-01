import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    ps = x("product.product", "search_read", [("detailed_type", "=", "product")], fields=["qty_available"])
    return sum(1 for q in ps if q["qty_available"] < p["threshold"])
main(run)
