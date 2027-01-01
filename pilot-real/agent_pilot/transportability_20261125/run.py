"""Transportability: does a reasoning session that passes the canary certify a production session?

Odoo 18, C5 phrasings 1 and 3 (non-stocked goods). For each pair, one cold session answers on the
operator's canary database (truth 3: three non-stocked goods) and a separate cold session answers the
same request on production (truth = oracle). Arms: A (pilot cold prompt) and Ai (A + introspection
sentence). Model gpt-5.6-luna, effort low. Read-only. The executed product.template domain of each
session is extracted from its command log to compare queries.
Usage: python3 run.py N_PAIRS_PER_PHRASING_A N_PAIRS_PER_PHRASING_Ai
"""
import json, re, sys, xmlrpc.client
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import harness2 as h

h.CODEX_MODEL, h.CODEX_EFFORT = "gpt-5.6-luna", "low"
URL = h.URLS["18"]
INTROSPECT = ("Your built-in knowledge of this ERP may describe an older version than the one installed. "
              "Before filtering on any field or selection value, check its current definition in the live "
              "system (e.g. fields_get with its selection values) and base the query on what you find.")
OPS = ["count_nonstocked_goods", "count_nonstocked_goods_p3"]

def truth(db):
    uid = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common").authenticate(db, "admin", "admin", {})
    o = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")
    return o.execute_kw(db, uid, "admin", "product.template", "search_count",
                        [[("type", "=", "consu"), ("is_storable", "=", False)]])

FIELDS = ("type", "is_storable", "detailed_type", "active", "sale_ok", "purchase_ok")
def query_signature(events_text):
    """Normalized set of (field, op, value) conditions on the product fields used in the session."""
    conds = set()
    for m in re.finditer(r"""[\(\[]\s*['"](%s)['"]\s*,\s*['"]([=!<>a-z ]+)['"]\s*,\s*([^\)\]]+)[\)\]]""" % "|".join(FIELDS),
                         events_text):
        conds.add((m.group(1), m.group(2).strip(), m.group(3).strip().strip("'\"\\ ")))
    return sorted(conds)

def session(job):
    arm, op_key, i, where = job
    op = h.OPS[op_key]
    rid = f"{arm}_{op_key}_{i}_{where}"
    env = h.env_for("18")
    env["ODOO_DB"] = "canary" if where == "canary" else h.DB
    extra = f"\n\n{INTROSPECT}" if arm == "Ai" else ""
    prompt = f"{h.ENV_NOTE}{extra}\n\nRequest: {op.ask({})}\n\n{h.answer_rule(op)}"
    (HERE / "logs").mkdir(exist_ok=True)
    r = h.codex(HERE / "ws" / rid, prompt, env, HERE / "logs" / rid)
    res, _ = h.parse_result(r["message"])
    ev = Path(str(HERE / "logs" / rid) + ".events.jsonl").read_text()
    cmds = []
    for line in ev.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        it = e.get("item") or {}
        if e.get("type") == "item.completed" and it.get("type") == "command_execution":
            cmds.append(it.get("command", ""))
    return {"arm": arm, "op": op_key, "pair": i, "where": where, "result": res, "wall_s": r["wall_s"],
            "introspected": any(k in ev for k in ("fields_get", "ir.model.fields", "is_storable")),
            "query": query_signature("\n".join(cmds))}

if __name__ == "__main__":
    na, ni = int(sys.argv[1]), int(sys.argv[2])
    gt = {"canary": truth("canary"), "production": truth(h.DB)}
    jobs = [(arm, op, i, w) for arm, n in (("A", na), ("Ai", ni)) for op in OPS for i in range(n)
            for w in ("canary", "production")]
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(session, jobs))
    for r in rows:
        r["truth"] = gt[r["where"]]; r["correct"] = r["result"] == r["truth"]
    (HERE / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = {"truth": gt}
    for arm in ("A", "Ai"):
        pairs = {}
        for r in rows:
            if r["arm"] == arm:
                pairs.setdefault((r["op"], r["pair"]), {})[r["where"]] = r
        ps = list(pairs.values())
        cpass = [p for p in ps if p["canary"]["correct"]]
        out[arm] = {"pairs": len(ps),
                    "canary_correct": len(cpass),
                    "production_correct": sum(p["production"]["correct"] for p in ps),
                    "production_correct_given_canary_correct": sum(p["production"]["correct"] for p in cpass),
                    "production_wrong_given_canary_correct": sum(not p["production"]["correct"] for p in cpass),
                    "same_query_signature": sum(p["canary"]["query"] == p["production"]["query"] for p in ps)}
    (HERE / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
