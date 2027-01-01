"""Pooled analysis across agent-pilot replicates (exploratory).

Pools replicates 1-5 and compares the cold agent (A) with the tool-building arms
(D in replicates 1-2, D+ in 3-5). Uncertainty by a two-level cluster bootstrap
(resample replicates, then operations within each replicate). Also computes the human-review
cost model (review rate from Kemerer & Paulk 2009, with sensitivity) and the break-even
volumes it implies.
Usage: python3 -I pooled_stats.py  -> pooled_stats.json
"""
import json, math, random, statistics as st
from collections import defaultdict

RUNS = {"1": "run1_final", "2": "run2", "3": "run3", "4": "run4", "5": "run5", "6": "run6", "7": "run7"}
rows = []
for rep, run in RUNS.items():
    for l in open(f"{run}/results.jsonl"):
        r = json.loads(l)
        if r["arm"] in ("A", "D"):
            r["rep"] = rep
            rows.append(r)

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]

def summarize(rs):
    out = {}
    for arm in ("A", "D"):
        a = [r for r in rs if r["arm"] == arm]
        k = sum(r["outcome"] == "success" for r in a)
        out[arm] = {"n": len(a), "success": k, "wilson95": wilson(k, len(a)),
                    "silent": sum(r["outcome"] == "silent_failure" for r in a),
                    "time_s": round(sum(r["total_s"] for r in a), 1)}
    return out

def time_ratio(rs):
    a = sum(r["total_s"] for r in rs if r["arm"] == "A"); d = sum(r["total_s"] for r in rs if r["arm"] == "D")
    return d / a

def acc_diff(rs):
    a = [r for r in rs if r["arm"] == "A"]; d = [r for r in rs if r["arm"] == "D"]
    return sum(r["outcome"] == "success" for r in d) / len(d) - sum(r["outcome"] == "success" for r in a) / len(a)

def boot(rs, f, B=4000, seed=1):
    rng = random.Random(seed)
    by = defaultdict(lambda: defaultdict(list))
    for r in rs:
        by[r["rep"]][r["op"]].append(r)
    reps = list(by)
    vals = []
    for _ in range(B):
        sample = []
        for rep in (rng.choice(reps) for _ in reps):
            ops = list(by[rep])
            for op in (rng.choice(ops) for _ in ops):
                sample += by[rep][op]
        try:
            vals.append(f(sample))
        except ZeroDivisionError:
            pass
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals))], 3)]

res = {"pooled_all": summarize(rows)}
res["pooled_all"]["time_ratio"] = {"point": round(time_ratio(rows), 3), "boot95": boot(rows, time_ratio)}
res["pooled_all"]["accuracy_diff_D_minus_A"] = {"point": round(acc_diff(rows), 3), "boot95": boot(rows, acc_diff)}
dplus = [r for r in rows if r["rep"] in ("3", "4", "5", "6", "7")]
res["dplus_reps_3_5"] = summarize(dplus)
res["dplus_reps_3_5"]["time_ratio"] = {"point": round(time_ratio(dplus), 3), "boot95": boot(dplus, time_ratio)}
res["dplus_reps_3_5"]["accuracy_diff_D_minus_A"] = {"point": round(acc_diff(dplus), 3), "boot95": boot(dplus, acc_diff)}
c5 = [r for r in rows if r["rep"] in ("3", "5", "6", "7") and r["op"].startswith("count_nonstocked") and r["version"] == "18"]
res["c5_after_upgrade_reps_3_5"] = summarize(c5)

# ---- human review cost model -------------------------------------------------------------
loc = [r["tool_loc"] + r["contract_lines"] for r in json.load(open("review_loc.json"))]
build_s = st.median([r["total_s"] for r in rows if r.get("mode") == "build" and r["rep"] in ("2", "3", "5")])
cold_s = st.median([r["total_s"] for r in rows if r.get("mode") == "cold" and r["rep"] in ("2", "3", "5")])
reuse_s = 5.0  # routed reuse (replicates 4-5, median ~4.4 s routing + ~0.5 s execution)
model = {"artifacts": len(loc), "median_review_lines": st.median(loc), "build_s": build_s, "cold_s": cold_s,
         "reuse_s": reuse_s, "overhead_s": 120, "rates": {}}
for rate in (100, 200, 500):  # lines per hour; 200 = Kemerer & Paulk (2009) recommended upper bound
    review_s = st.median(loc) / rate * 3600 + 120
    b = build_s + review_s
    model["rates"][rate] = {"review_s": round(review_s), "effective_build_s": round(b),
                            "breakeven_vs_cold": math.ceil(b / (cold_s - reuse_s)),
                            "breakeven_vs_warm_human_10s": math.ceil(b / (10 - reuse_s))}
res["human_review_model"] = model
json.dump(res, open("pooled_stats.json", "w"), indent=1)
print(json.dumps(res, indent=1))
