import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    ts = x("product.template", "search_read", [("detailed_type", "!=", "service")], fields=["uom_id", "uom_po_id"])
    return sum(1 for t in ts if t["uom_id"] and t["uom_po_id"] and t["uom_id"][0] != t["uom_po_id"][0])
main(run)
