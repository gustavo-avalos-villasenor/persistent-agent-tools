import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    eq = x("maintenance.equipment", "search", [("name", "=", p["equipment"])])
    if len(eq) != 1: raise ValueError(f"expected one equipment named {p['equipment']!r}, found {len(eq)}")
    return x("maintenance.request", "create", {"name": p["title"], "equipment_id": eq[0],
             "maintenance_type": "corrective", "priority": str(p["priority"])})
main(run)
