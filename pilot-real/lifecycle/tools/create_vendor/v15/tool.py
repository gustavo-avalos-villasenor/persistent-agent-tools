import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    c = x("res.country", "search", [("code", "=", p["country_code"])])
    if len(c) != 1: raise ValueError("country not found")
    tag = x("res.partner.category", "search", [("name", "=", "Vendor")])
    tag = tag[0] if tag else x("res.partner.category", "create", {"name": "Vendor"})
    return x("res.partner", "create", {"name": p["name"], "is_company": True, "country_id": c[0],
             "category_id": [(4, tag)]})
main(run)
