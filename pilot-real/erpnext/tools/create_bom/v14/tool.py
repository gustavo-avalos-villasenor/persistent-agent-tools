import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    bom = f.insert("BOM", {"item": p["item"], "quantity": 1, "is_active": 1, "is_default": 1,
                   "items": [{"item_code": c, "qty": q} for c, q in p["components"]]})
    f.submit("BOM", bom["name"])
    return bom["name"]
main(run)
