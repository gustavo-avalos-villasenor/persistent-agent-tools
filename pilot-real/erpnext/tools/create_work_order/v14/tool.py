import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    boms = f.get_list("BOM", ["name"], [["item", "=", p["item"]], ["is_default", "=", 1], ["docstatus", "=", 1]])
    if not boms: raise ValueError("no default BOM")
    wo = f.insert("Work Order", {"production_item": p["item"], "bom_no": boms[0]["name"], "qty": p["qty"],
                  "wip_warehouse": p["wip"], "fg_warehouse": p["fg"]})
    f.submit("Work Order", wo["name"])
    return wo["name"]
main(run)
