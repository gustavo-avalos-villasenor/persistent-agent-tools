import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    t = x("product.template", "create", {"name": p["name"], "type": "consu", "is_storable": True})
    pid = x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
    loc = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    q = x("stock.quant", "create", {"product_id": pid, "location_id": loc, "inventory_quantity": p["quantity"]})
    call_none_ok(x, "stock.quant", "action_apply_inventory", [q])
    return t
main(run)
