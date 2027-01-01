import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    qs = x("stock.quant", "search_read", [("product_id.detailed_type", "=", "product"),
           ("location_id.usage", "=", "internal")], fields=["quantity"])
    return round(sum(q["quantity"] for q in qs), 3)
main(run)
