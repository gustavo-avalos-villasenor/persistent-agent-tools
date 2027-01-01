import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from common import conn, main, call_none_ok

def run(x, p):
    return x("maintenance.request", "search_count", [("stage_id.done", "=", False), ("archive", "=", False)])
main(run)
