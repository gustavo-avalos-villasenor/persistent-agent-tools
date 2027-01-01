import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    return f.insert("Supplier", {"supplier_name": p["name"], "supplier_group": "All Supplier Groups",
                                 "supplier_type": "Company", "country": p["country"]})["name"]
main(run)
