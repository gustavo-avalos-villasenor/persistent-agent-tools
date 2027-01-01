"""Ablation: is the cold agent's C5 failure on Odoo 18 caused by skipping schema
introspection (i.e. trusting the model's pretrained Odoo knowledge)?

Arms (same model gpt-5.6-luna, effort low, same request, Odoo 18 production db 'pilot'):
  A   : the pilot's cold-agent prompt, unchanged
  Ai  : A plus one sentence asking it to check the live schema before relying on prior knowledge
Phrasings 1 and 3 only (phrasing 2 is ambiguous about 'combo' products). Read-only task.
"""
import json, sys, time, xmlrpc.client
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "/home/Papers/Determ/adapt-research/pilot-real/agent_pilot")
import harness2 as h

h.CODEX_MODEL, h.CODEX_EFFORT = "gpt-5.6-luna", "low"
OUT = Path(__file__).resolve().parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
INTROSPECT = ("Your built-in knowledge of this ERP may describe an older version than the one installed. "
              "Before filtering on any field or selection value, check its current definition in the live "
              "system (e.g. fields_get with its selection values) and base the query on what you find.")

def truth():
    u = "http://127.0.0.1:8070"
    uid = xmlrpc.client.ServerProxy(f"{u}/xmlrpc/2/common").authenticate("pilot", "admin", "admin", {})
    o = xmlrpc.client.ServerProxy(f"{u}/xmlrpc/2/object")
    return o.execute_kw("pilot", uid, "admin", "product.template", "search_count",
                        [[("type", "=", "consu"), ("is_storable", "=", False)]])

def one(job):
    arm, opkey, i = job
    op = h.OPS[opkey]
    rid = f"{arm}_{opkey}_{i}"
    wd = OUT / "ws" / rid
    extra = f"\n\n{INTROSPECT}" if arm == "Ai" else ""
    prompt = f"{h.ENV_NOTE}{extra}\n\nRequest: {op.ask({})}\n\n{h.answer_rule(op)}"
    (OUT / "logs").mkdir(exist_ok=True)
    r = h.codex(wd, prompt, h.env_for("18"), OUT / "logs" / rid)
    res, _ = h.parse_result(r["message"])
    ev = Path(str(OUT / "logs" / rid) + ".events.jsonl").read_text()
    looked = any(k in ev for k in ("fields_get", "ir.model.fields", "is_storable"))
    return {"arm": arm, "op": opkey, "i": i, "result": res, "wall_s": r["wall_s"],
            "commands": r["commands"], "introspected": looked, "usage": r["usage"]}

if __name__ == "__main__":
    gt = truth()
    jobs = [(a, o, i) for i in range(N) for a in ("A", "Ai")
            for o in ("count_nonstocked_goods", "count_nonstocked_goods_p3")]
    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(one, jobs))
    for r in rows:
        r["ground_truth"] = gt
        r["correct"] = r["result"] == gt
    (OUT / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    for arm in ("A", "Ai"):
        rs = [r for r in rows if r["arm"] == arm]
        print(arm, f"correct {sum(r['correct'] for r in rs)}/{len(rs)}",
              f"introspected {sum(r['introspected'] for r in rs)}/{len(rs)}",
              "answers", [r["result"] for r in rs],
              "median_s", sorted(r["wall_s"] for r in rs)[len(rs) // 2])
