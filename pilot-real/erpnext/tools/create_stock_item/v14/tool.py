import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    """Create a stock item and receive p['qty'] units into p['warehouse']."""
    f.insert("Item", {"item_code": p["item"], "item_name": p["item"], "item_group": "Products",
                      "stock_uom": "Nos", "is_stock_item": 1})
    se = f.insert("Stock Entry", {"stock_entry_type": "Material Receipt", "purpose": "Material Receipt",
                  "items": [{"item_code": p["item"], "qty": p["qty"], "t_warehouse": p["warehouse"],
                             "basic_rate": 10, "conversion_factor": 1}]})
    f.submit("Stock Entry", se["name"])
    return p["item"]
main(run)
