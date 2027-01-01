import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    """Move `quantity` units of product `product` from WH/Stock to location `dest` (complete name)."""
    wh = x("stock.warehouse", "search_read", [], fields=["lot_stock_id", "int_type_id"], limit=1)[0]
    src = wh["lot_stock_id"][0]
    dest = x("stock.location", "search", [("complete_name", "=", p["dest"])])
    prod = x("product.product", "search", [("name", "=", p["product"])])
    if len(dest) != 1 or len(prod) != 1: raise ValueError("destination or product not unique")
    pick = x("stock.picking", "create", {"picking_type_id": wh["int_type_id"][0], "location_id": src,
             "location_dest_id": dest[0], "move_ids_without_package": [(0, 0, {"name": p["product"],
             "product_id": prod[0], "product_uom_qty": p["quantity"], "location_id": src,
             "location_dest_id": dest[0], "product_uom": x("product.product", "read", [prod[0]],
             fields=["uom_id"])[0]["uom_id"][0]})]})
    x("stock.picking", "action_confirm", [pick])
    x("stock.picking", "action_assign", [pick])
    for mv in x("stock.move", "search_read", [("picking_id", "=", pick)], fields=["product_uom_qty"]):
        x("stock.move", "write", [mv["id"]], {"quantity": mv["product_uom_qty"], "picked": True})
    res = call_none_ok(x, "stock.picking", "button_validate", [pick])
    state = x("stock.picking", "read", [pick], fields=["state"])[0]["state"]
    if state != "done": raise ValueError(f"picking not done: {state}")
    return pick
main(run)
