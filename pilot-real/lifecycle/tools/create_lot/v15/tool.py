import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    pr = x("product.product", "search", [("name", "=", p["product"])])
    if len(pr) != 1: raise ValueError("product not unique")
    company = x("res.users", "read", [x("res.users", "search", [("login", "=", os.environ["ODOO_USER"])])[0]], fields=["company_id"])[0]["company_id"][0]
    return x("stock.production.lot", "create", {"name": p["lot"], "product_id": pr[0], "company_id": company})
main(run)
