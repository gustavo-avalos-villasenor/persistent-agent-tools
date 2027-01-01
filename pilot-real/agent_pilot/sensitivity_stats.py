"""Sensitivity analyses added 2026-11-25 (exploratory).

1. Pooled A vs D/D+ excluding C5 phrasing 2 ("stock levels are not managed ... excluding
   services"), whose oracle is ambiguous on Odoo 18: the 'combo' product type introduced in 18
   satisfies its literal wording, and every wrong cold answer on it (5) counted that product.
2. Repair size as a diff between the v17 build and the v18 repair of the same tool (tool.py +
   contract.json), instead of the repaired tool's full length.
3. Lifetime review model: initial review of the full tool, then per release the expected
   review of a repair diff (break probability from the 82 lifecycle encounters).
Usage: python3 -I sensitivity_stats.py  -> sensitivity_stats.json
"""
import difflib, glob, json, math, random, re, statistics as st
from collections import defaultdict

RUNS = {"1": "run1_final", "2": "run2", "3": "run3", "4": "run4", "5": "run5", "6": "run6", "7": "run7"}
rows = []
for rep, run in RUNS.items():
    for l in open(f"{run}/results.jsonl"):
        r = json.loads(l)
        if r["arm"] in ("A", "D"):
            r["rep"] = rep
            rows.append(r)

def ok(r): return r["outcome"] == "success"

def summarize(rs):
    out = {}
    for arm in ("A", "D"):
        a = [r for r in rs if r["arm"] == arm]
        out[arm] = {"n": len(a), "success": sum(map(ok, a)), "rate": round(sum(map(ok, a)) / len(a), 4),
                    "silent": sum(r["outcome"] == "silent_failure" for r in a)}
    return out

def acc_diff(rs):
    a = [r for r in rs if r["arm"] == "A"]; d = [r for r in rs if r["arm"] == "D"]
    return sum(map(ok, d)) / len(d) - sum(map(ok, a)) / len(a)

def time_ratio(rs):
    return sum(r["total_s"] for r in rs if r["arm"] == "D") / sum(r["total_s"] for r in rs if r["arm"] == "A")

def boot(rs, f, B=4000, seed=1):
    rng = random.Random(seed)
    by = defaultdict(lambda: defaultdict(list))
    for r in rs:
        by[r["rep"]][r["op"]].append(r)
    reps, vals = list(by), []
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

res = {}
for name, keep in (("all", lambda r: True), ("excluding_c5_p2", lambda r: r["op"] != "count_nonstocked_goods_p2")):
    rs = [r for r in rows if keep(r)]
    s = summarize(rs)
    s["accuracy_diff_D_minus_A"] = {"point": round(acc_diff(rs), 3), "boot95": boot(rs, acc_diff)}
    s["time_ratio"] = {"point": round(time_ratio(rs), 3), "boot95": boot(rs, time_ratio)}
    c5 = [r for r in rs if r["rep"] in ("3", "5", "6", "7") and r["op"].startswith("count_nonstocked") and r["version"] == "18"]
    s["c5_after_upgrade_reps_3_5_7"] = summarize(c5)
    res[name] = s

# repair diffs
diffs = []
for rep_dir in glob.glob("run*/logs/D_v18_*_repair_*_artifacts"):
    run = rep_dir.split("/")[0]
    if run == "run1b":
        continue
    op = re.search(r"D_v18_(.+?)_\d+_repair", rep_dir).group(1)
    builds = sorted(glob.glob(f"{run}/logs/D_v17_{op}_*_build_artifacts"))
    if not builds:
        continue
    def lines(d):
        out = []
        for f in ("tool.py", "contract.json"):
            try:
                out += open(f"{d}/{f}").read().splitlines()
            except OSError:
                pass
        return out
    a, b = lines(builds[0]), lines(rep_dir)
    changed = sum(1 for l in difflib.unified_diff(a, b, lineterm="", n=0)
                  if l[:1] in "+-" and not l.startswith(("+++", "---")))
    diffs.append({"run": run, "op": op, "full_lines": len(b), "changed_lines": changed})
res["repair_diffs"] = {"n": len(diffs), "median_full_lines": st.median(d["full_lines"] for d in diffs),
                       "median_changed_lines": st.median(d["changed_lines"] for d in diffs), "items": diffs}

# lifetime review model (machine values as in pooled_stats.py)
pooled = json.load(open("pooled_stats.json"))["human_review_model"]
build_s, cold_s, reuse_s, over = pooled["build_s"], pooled["cold_s"], pooled["reuse_s"], pooled["overhead_s"]
full, diff = pooled["median_review_lines"], res["repair_diffs"]["median_changed_lines"]
p_break, repair_machine_s = 11 / 82, 45
life = {}
for rate in (100, 200, 500):
    r0 = full / rate * 3600 + over
    rr = diff / rate * 3600 + over
    per = {}
    for K in (1, 2, 4, 8):
        total = build_s + r0 + (K - 1) * p_break * (rr + repair_machine_s)
        per[K] = {"breakeven_total": math.ceil(total / (cold_s - reuse_s)),
                  "per_release": round(math.ceil(total / (cold_s - reuse_s)) / K, 1)}
    life[rate] = {"initial_review_s": round(r0), "repair_review_s": round(rr), "releases": per}
res["lifetime_review_model"] = {"p_break_per_release": round(p_break, 3), "repair_machine_s": repair_machine_s,
                                "rates": life}
json.dump(res, open("sensitivity_stats.json", "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "repair_diffs"}, indent=1))
print("repair diffs:", res["repair_diffs"]["n"], res["repair_diffs"]["median_full_lines"], res["repair_diffs"]["median_changed_lines"])
