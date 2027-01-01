import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    return x("product.template", "search_count", [("type", "=", "consu"), ("is_storable", "=", False)])
main(run)
