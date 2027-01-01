"""Descriptive statistics for pilot runs (exploratory; no hypothesis tests).

For each run: success rate per arm with Wilson 95% intervals, and the ratio of total
wall-clock time (and output tokens) of each arm to arm A, with a paired bootstrap 95%
interval that resamples request slots (op, version, request) with replacement.
Usage: python3 -I stats.py RUN_DIR [RUN_DIR ...]  -> prints and writes stats.json
"""
import json, math, random, sys
from collections import defaultdict

def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(c - h, 3), round(c + h, 3)

def out_tokens(r):
    if r.get("llm_total"):
        return r["llm_total"]["output_tokens"]
    t = (r.get("llm") or {}).get("usage", {}).get("output_tokens", 0)
    prev = (r.get("previous_session") or {}).get("llm") or {}
    return t + prev.get("usage", {}).get("output_tokens", 0)

def analyze(run):
    rows = [json.loads(l) for l in open(f"{run}/results.jsonl")]
    slots = defaultdict(dict)
    for r in rows:
        slots[(r["op"], r["version"], r["request"])][r["arm"]] = r
    arms = sorted({r["arm"] for r in rows})
    res = {"run": run, "arms": {}}
    for a in arms:
        rs = [r for r in rows if r["arm"] == a]
        k = sum(r["outcome"] == "success" for r in rs)
        res["arms"][a] = {"n": len(rs), "success": k, "wilson95": wilson(k, len(rs)),
                          "silent": sum(r["outcome"] == "silent_failure" for r in rs),
                          "time_s": round(sum(r["total_s"] for r in rs), 1),
                          "output_tokens": sum(out_tokens(r) for r in rs)}
    keys = [k for k, v in slots.items() if all(a in v for a in arms)]
    rng = random.Random(0)
    for a in arms:
        if a == "A":
            continue
        def ratio(ks, f):
            num = sum(f(slots[k][a]) for k in ks); den = sum(f(slots[k]["A"]) for k in ks)
            return num / den if den else float("nan")
        for name, f in (("time", lambda r: r["total_s"]), ("output_tokens", out_tokens)):
            point = ratio(keys, f)
            boots = sorted(ratio([rng.choice(keys) for _ in keys], f) for _ in range(2000))
            res["arms"][a][f"{name}_ratio_vs_A"] = {"point": round(point, 3),
                                                   "boot95": (round(boots[50], 3), round(boots[1949], 3))}
    return res

if __name__ == "__main__":
    allres = [analyze(r) for r in sys.argv[1:]]
    json.dump(allres, open("stats.json", "w"), indent=1)
    for res in allres:
        print("==", res["run"])
        for a, d in res["arms"].items():
            print(f"  {a:3s} success {d['success']}/{d['n']} {d['wilson95']}  silent={d['silent']}  "
                  f"time={d['time_s']}s  out_tok={d['output_tokens']}  "
                  + " ".join(f"{k}={v}" for k, v in d.items() if k.endswith("_vs_A")))
