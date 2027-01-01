import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    groups = f.get_list("Supplier Group", ["name"], [["is_group", "=", 0]], limit=1)
    if not groups: raise ValueError("no non-group supplier group")
    return f.insert("Supplier", {"supplier_name": p["name"], "supplier_group": groups[0]["name"],
                                 "supplier_type": "Company", "country": p["country"]})["name"]
main(run)
