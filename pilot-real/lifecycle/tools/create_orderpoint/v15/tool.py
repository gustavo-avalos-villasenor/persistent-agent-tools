import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    pr = x("product.product", "search", [("name", "=", p["product"])])
    if len(pr) != 1: raise ValueError("product not unique")
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]
    return x("stock.warehouse.orderpoint", "create", {"product_id": pr[0], "location_id": wh["lot_stock_id"][0],
             "warehouse_id": wh["id"], "product_min_qty": p["min"], "product_max_qty": p["max"]})
main(run)
