import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    pr = x("product.product", "search", [("name", "=", p["product"])])
    if len(pr) != 1: raise ValueError("product not unique")
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    uom = x("product.product", "read", [pr[0]], fields=["uom_id"])[0]["uom_id"][0]
    s = x("stock.scrap", "create", {"product_id": pr[0], "scrap_qty": p["quantity"], "location_id": wh,
          "product_uom_id": uom})
    call_none_ok(x, "stock.scrap", "action_validate", [s])
    if x("stock.scrap", "read", [s], fields=["state"])[0]["state"] != "done": raise ValueError("scrap not done")
    return s
main(run)
