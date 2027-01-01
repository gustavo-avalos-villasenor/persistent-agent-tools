import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    loc = x("stock.location", "search", [("complete_name", "=", p["location"])])
    if len(loc) != 1: raise ValueError("location not unique")
    qs = x("stock.quant", "search_read", [("location_id", "child_of", loc[0])], fields=["quantity"])
    return round(sum(q["quantity"] for q in qs), 3)
main(run)
