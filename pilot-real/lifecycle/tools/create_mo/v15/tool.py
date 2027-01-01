import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    pr = x("product.product", "search", [("name", "=", p["product"])])
    if len(pr) != 1: raise ValueError("product not unique")
    tmpl = x("product.product", "read", [pr[0]], fields=["product_tmpl_id", "uom_id"])[0]
    bom = x("mrp.bom", "search", [("product_tmpl_id", "=", tmpl["product_tmpl_id"][0])], limit=1)
    if not bom: raise ValueError("no bill of materials")
    mo = x("mrp.production", "create", {"product_id": pr[0], "product_qty": p["quantity"],
           "product_uom_id": tmpl["uom_id"][0], "bom_id": bom[0]})
    m = x("mrp.production", "read", [mo], fields=["move_raw_ids", "location_src_id", "production_location_id"])[0]
    if not m["move_raw_ids"]:  # RPC create does not run the UI onchange that explodes the BOM
        lines = x("mrp.bom.line", "search_read", [("bom_id", "=", bom[0])], fields=["product_id", "product_qty", "product_uom_id"])
        x("mrp.production", "write", [mo], {"move_raw_ids": [(0, 0, {
            "name": l["product_id"][1], "product_id": l["product_id"][0], "product_uom": l["product_uom_id"][0],
            "product_uom_qty": l["product_qty"] * p["quantity"], "location_id": m["location_src_id"][0],
            "location_dest_id": m["production_location_id"][0]}) for l in lines]})
    x("mrp.production", "action_confirm", [mo])
    return mo
main(run)
