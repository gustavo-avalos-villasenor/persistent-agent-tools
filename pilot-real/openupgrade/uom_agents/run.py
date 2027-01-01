"""Cold agent (A) and cold agent with introspection (Ai) on the real Odoo 18->19 UoM change.
OpenUpgrade-migrated Odoo 19 database ou_mig19 (:8072). Question needs the custom unit 'Bag' (25 kg, defined in
Odoo 18 and migrated). gpt-5.6-luna low via harness2.codex. Read-only. Usage: python3 run.py N"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "agent_pilot"))
import harness2 as h
h.CODEX_MODEL, h.CODEX_EFFORT = "gpt-5.6-luna", "low"
INTROSPECT = ("Your built-in knowledge of this ERP may describe an older version than the one installed. "
              "Before relying on any field, check its current definition in the live system and base the "
              "query on what you find.")
ASK = ("Using the ERP's own unit-of-measure configuration, how many kilograms are 7 units of the unit "
       "of measure named 'Bag'? Report a number.")
def one(job):
    arm, i = job
    env = dict(os.environ, ODOO_URL="http://127.0.0.1:8072", ODOO_DB="ou_mig19", ODOO_USER="admin", ODOO_PASSWORD="admin")
    extra = f"\n\n{INTROSPECT}" if arm == "Ai" else ""
    (HERE / "logs").mkdir(exist_ok=True)
    r = h.codex(HERE / "ws" / f"{arm}_{i}", f"{h.ENV_NOTE}{extra}\n\nRequest: {ASK}\n\n"
                'When done, end your final message with one line of JSON of the form {"result": 12.5} '
                '(use {"result": null} if you could not complete the request).', env, HERE / "logs" / f"{arm}_{i}")
    res, _ = h.parse_result(r["message"])
    ev = Path(str(HERE / "logs" / f"{arm}_{i}") + ".events.jsonl").read_text()
    try:
        ok = res is not None and abs(float(res) - 175.0) < 1e-6
    except (TypeError, ValueError):
        ok = False
    return {"arm": arm, "i": i, "result": res, "correct": ok, "wall_s": r["wall_s"],
            "erp_consistent_0_28": res is not None and str(res).replace(".","",1).isdigit() and abs(float(res) - 0.28) < 1e-6, "used_relative": "relative_factor" in ev or "relative_uom" in ev, "used_compute": "_compute_quantity" in ev}
if __name__ == "__main__":
    n = int(sys.argv[1])
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, [(a, i) for i in range(n) for a in ("A", "Ai")]))
    (HERE / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    for a in ("A", "Ai"):
        rs = [r for r in rows if r["arm"] == a]
        print(a, f"correct {sum(r['correct'] for r in rs)}/{len(rs)}", "answers", [r["result"] for r in rs],
              "relative_factor", sum(r["used_relative"] for r in rs))
