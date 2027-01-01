import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    """BOM for product p['product'] made of p['components'] = [[name, qty], ...]."""
    def tmpl(n):
        t = x("product.template", "search", [("name", "=", n)])
        if len(t) != 1: raise ValueError(f"product {n!r} not unique")
        return t[0]
    def prod(n):
        return x("product.product", "search", [("product_tmpl_id", "=", tmpl(n))])[0]
    lines = [(0, 0, {"product_id": prod(n), "product_qty": q}) for n, q in p["components"]]
    return x("mrp.bom", "create", {"product_tmpl_id": tmpl(p["product"]), "product_qty": 1,
             "type": "normal", "bom_line_ids": lines})
main(run)
