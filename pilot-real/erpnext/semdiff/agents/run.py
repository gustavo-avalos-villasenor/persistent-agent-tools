"""Cold agent (A) and cold agent with introspection (Ai) on the real ERPNext v15 batch change.
Migrated v15 site diffmig.localhost; question about batch Bt15-0001 (created after the upgrade, truth 15).
gpt-5.6-luna, effort low, via harness2.codex. Read-only request. Usage: python3 run.py N"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "agent_pilot"))
import harness2 as h
h.CODEX_MODEL, h.CODEX_EFFORT = "gpt-5.6-luna", "low"
NOTE = ("The company's ERPNext is reachable over its REST API at ERP_URL; send the HTTP header Host set to "
        "ERP_SITE, and log in with ERP_USER and ERP_PASSWORD (read them from the environment; do not hard-code "
        "them). Work only inside the current directory and do not read files outside it. Do not modify or "
        "delete any record.")
INTROSPECT = ("Your built-in knowledge of this ERP may describe an older version than the one installed. "
              "Before relying on any field, check its current definition in the live system and base the "
              "query on what you find.")
ASK = ("How many units of batch Bt15-0001 of item SD-BATCH-t15 are currently in stock (all warehouses)? "
       "Report a number.")
def one(job):
    arm, i = job
    env = dict(os.environ, ERP_URL="http://127.0.0.1:8115", ERP_SITE="diffmig.localhost", ERP_USER="Administrator",
               ERP_PASSWORD="admin")
    extra = f"\n\n{INTROSPECT}" if arm == "Ai" else ""
    (HERE / "logs").mkdir(exist_ok=True)
    r = h.codex(HERE / "ws" / f"{arm}_{i}", f"{NOTE}{extra}\n\nRequest: {ASK}\n\n"
                'When done, end your final message with one line of JSON of the form {"result": 12.5} '
                '(use {"result": null} if you could not complete the request).', env, HERE / "logs" / f"{arm}_{i}")
    res, _ = h.parse_result(r["message"])
    ev = Path(str(HERE / "logs" / f"{arm}_{i}") + ".events.jsonl").read_text()
    return {"arm": arm, "i": i, "result": res, "correct": res is not None and abs(float(res) - 15.0) < 1e-6,
            "wall_s": r["wall_s"], "used_bundle": "Serial and Batch" in ev or "serial_and_batch" in ev,
            "used_sle_batch_no": "batch_no" in ev and "Stock Ledger Entry" in ev}
if __name__ == "__main__":
    n = int(sys.argv[1])
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, [(a, i) for i in range(n) for a in ("A", "Ai")]))
    (HERE / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    for a in ("A", "Ai"):
        rs = [r for r in rows if r["arm"] == a]
        print(a, f"correct {sum(r['correct'] for r in rs)}/{len(rs)}", "answers", [r["result"] for r in rs],
              "bundle", sum(r["used_bundle"] for r in rs))
