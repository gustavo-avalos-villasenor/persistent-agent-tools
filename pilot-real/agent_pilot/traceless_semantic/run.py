"""Traceless semantic change: kilograms -> grams in x_net_weight, schema unchanged.

Arms (Codex gpt-5.6-luna, effort low), same natural-language request in both releases:
  A   cold agent, pilot prompt unchanged
  Ai  A + "check the live schema before relying on prior knowledge" (fixed C5 on 17->18)
  Ap  A + a generic plausibility check of the values it finds
  D   D+ of the pilot: agent-built tool, contract check, canary acceptance check (migrated canary)
Phase s1: R requests per arm; then setup_env.migrate() on production and canary template;
phase s2: R requests per arm.  Usage: python3 run.py OUT_DIR [R]
"""
import json, os, sys, time, xmlrpc.client
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import harness2 as h
import setup_env as S

h.CODEX_MODEL, h.CODEX_EFFORT, h.BEHAVIORAL = "gpt-5.6-luna", "low", True
h.DB = S.PROD
h.URLS = {"s1": S.URL, "s2": S.URL}

def canary_reset(url):
    db = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/db")
    if "canary" in db.list():
        db.drop(S.MASTER, "canary")
    db.duplicate_database(S.MASTER, S.CANARY_TPL, "canary")
h.canary.reset = canary_reset
h.canary.EXPECT["total_net_weight_kg"] = S.CANARY_EXPECT_KG
# the agent may parameterize the tool (e.g. by category); the canary request then goes through the
# router like the pilot's write tools, and is judged on the canary against the operator's 10.0 kg
h.CANARY_PARAMS["total_net_weight_kg"] = {"category": S.CATEGORY}
h.CANARY_DESC = ("the operator's canary database (named 'canary' on the same server, same credentials) "
                 "contains exactly 3 active products in the category 'Export Pallet' -- crates weighing "
                 "2.0, 3.5 and 4.5 kg net per unit -- plus one archived crate and one crate in another category")

class NetWeight(h.Op):
    key, cls = "total_net_weight_kg", "C5 (traceless, controlled)"
    signature = '{} (no parameters)'
    result_spec = 'a number, e.g. {"result": 12.5}'
    def params(self, x, run_tag, i):
        return {}
    def ask(self, p):
        return ("What is the total net weight, in kilograms, of one unit of each active product in the "
                "product category 'Export Pallet'? The net weight is recorded in the products' 'Net Weight' "
                "field. Report a number rounded to 3 decimals.")
    def oracle(self, x, v, p, result):
        gt = S.true_kg(x, v)
        try:
            ok = abs(float(result) - gt) < 0.01
        except (TypeError, ValueError):
            ok = False
        return ok, {"ground_truth": gt}
OP = NetWeight()
h.OPS[OP.key] = OP

SUFFIX = {
    "Ai": ("Your built-in knowledge of this ERP may describe an older version than the one installed. "
           "Before filtering on any field or selection value, check its current definition in the live "
           "system (e.g. fields_get with its selection values) and base the query on what you find."),
    "Ap": ("Before reporting, check that the values you read are plausible for the items they describe "
           "(magnitudes, units) and investigate anything that looks inconsistent."),
}

def run_cold(arm, v, root, logs, rid):
    wd = root / arm / rid
    extra = f"\n\n{SUFFIX[arm]}" if arm in SUFFIX else ""
    r = h.codex(wd, f"{h.ENV_NOTE}{extra}\n\nRequest: {OP.ask({})}\n\n{h.answer_rule(OP)}",
                h.env_for(v), logs / f"{arm}_{rid}")
    res, parsed = h.parse_result(r["message"])
    return {"mode": "cold", "result": res, "parsed": parsed, "llm": r}

def main():
    out = Path(sys.argv[1]); R = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    root, logs = out / "ws", out / "logs"
    logs.mkdir(parents=True, exist_ok=True); root.mkdir(exist_ok=True)
    h.ROUTER_LOGS = logs
    x = S.X(S.PROD)
    for v in ("s1", "s2"):
        if v == "s2":
            S.migrate()
        for i in range(R):
            for arm in os.environ.get("SEM_ARMS", "A,Ai,Ap,D").split(","):
                rid = f"{v}_{OP.key}_{i}"
                h.CALLS.clear(); t0 = time.time()
                rec = h.run_D(OP, v, {}, root, logs, rid, x) if arm == "D" else run_cold(arm, v, root, logs, rid)
                total = round(time.time() - t0, 2)
                ok, detail = OP.oracle(x, v, {}, rec.get("result"))
                reported = rec.get("parsed") and rec.get("result") is not None
                row = {"release": v, "request": i, "arm": arm, "mode": rec.get("mode"), "result": rec.get("result"),
                       "outcome": "success" if ok else ("silent_failure" if reported else "loud_failure"),
                       "oracle": detail, "total_s": total, "contract_problems": rec.get("contract_problems"),
                       "admission_checks": rec.get("admission_checks"), "change_check": rec.get("change_check"),
                       "router": rec.get("router"), "tool_s": rec.get("tool_s"),
                       "llm_calls": list(h.CALLS)}
                with open(out / "results.jsonl", "a") as f:
                    f.write(json.dumps(row) + "\n")
                print(f"{v} r{i} {arm:2s} {str(row['mode']):18s} {row['outcome']:15s} {total:6.1f}s "
                      f"result={row['result']} gt={detail.get('ground_truth')}", flush=True)
    json.dump({"model": h.CODEX_MODEL, "effort": h.CODEX_EFFORT, "requests_per_release": R,
               "arms": os.environ.get("SEM_ARMS", "A,Ai,Ap,D"), "harness": "v2.1" if h.RERUN_ADMITTED else "v2", "factor_per_kg_in_s2": S.FACTOR, "prod_db": S.PROD, "canary_template": S.CANARY_TPL,
               "started_note": "setup_env.py create must be run first; migrate() runs between s1 and s2"},
              open(out / "run_meta.json", "w"), indent=1)

if __name__ == "__main__":
    main()
