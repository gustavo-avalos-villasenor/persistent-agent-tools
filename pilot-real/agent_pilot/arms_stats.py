"""Four-arm comparison (A cold, Am notes, S skill library, D+ tools with contract+canary+routing)
on replicates 6-7 (Odoo 17 -> 18, gpt-5.6-luna low). Two-level cluster bootstrap
(replicate, then operation). Usage: python3 -I arms_stats.py run6 run7 -> arms_stats.json
"""
import json, math, random, sys
from collections import defaultdict

runs = sys.argv[1:]
rows = []
for k, run in enumerate(runs):
    for l in open(f"{run}/results.jsonl"):
        r = json.loads(l); r["rep"] = run; rows.append(r)

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]

def tok(r):
    return (r.get("llm_total") or {}).get("output_tokens", 0)

def ratio(rs, arm, f):
    a = sum(f(r) for r in rs if r["arm"] == "A"); b = sum(f(r) for r in rs if r["arm"] == arm)
    return b / a

def boot(rs, fn, B=4000, seed=2):
    rng = random.Random(seed)
    by = defaultdict(lambda: defaultdict(list))
    for r in rs:
        by[r["rep"]][r["op"]].append(r)
    reps = list(by); vals = []
    for _ in range(B):
        s = []
        for rep in (rng.choice(reps) for _ in reps):
            ops = list(by[rep])
            for op in (rng.choice(ops) for _ in ops):
                s += by[rep][op]
        try:
            vals.append(fn(s))
        except ZeroDivisionError:
            pass
    vals.sort()
    return [round(vals[int(.025 * len(vals))], 3), round(vals[int(.975 * len(vals))], 3)]

out = {}
for arm in ["A", "Am", "S", "D"]:
    a = [r for r in rows if r["arm"] == arm]
    if not a:
        continue
    k = sum(r["outcome"] == "success" for r in a)
    d = {"n": len(a), "success": k, "wilson95": wilson(k, len(a)),
         "silent": sum(r["outcome"] == "silent_failure" for r in a),
         "loud": sum(r["outcome"] == "loud_failure" for r in a),
         "time_s": round(sum(r["total_s"] for r in a), 1),
         "llm_sessions": sum((r.get("llm_total") or {}).get("sessions", 0) for r in a),
         "output_tokens": sum(tok(r) for r in a),
         "c5_after_upgrade": f"{sum(r['outcome'] == 'success' for r in a if r['op'] == 'count_nonstocked_goods' and r['version'] == '18')}/"
                             f"{sum(1 for r in a if r['op'] == 'count_nonstocked_goods' and r['version'] == '18')}"}
    if arm != "A":
        d["time_ratio_vs_A"] = {"point": round(ratio(rows, arm, lambda r: r["total_s"]), 3),
                                "boot95": boot(rows, lambda s, arm=arm: ratio(s, arm, lambda r: r["total_s"]))}
        d["token_ratio_vs_A"] = round(ratio(rows, arm, tok), 3)
    out[arm] = d
json.dump(out, open("arms_stats.json", "w"), indent=1)
for arm, d in out.items():
    print(arm, {k: v for k, v in d.items()})
