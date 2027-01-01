import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import main

def run(f, p):
    return len(f.get_list("Work Order", ["name"], [["docstatus", "=", 1], ["status", "=", "Not Started"]]))
main(run)
