import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Transfer", "purpose": "Material Transfer",
                  "items": [{"item_code": p["item"], "qty": p["qty"], "s_warehouse": p["from"],
                             "t_warehouse": p["to"], "conversion_factor": 1}]})
    f.submit("Stock Entry", se["name"])
    return se["name"]
main(run)
