"""Combine run1 (all ops except maintenance, whose task/oracle were faulty) with
run1b (maintenance rerun after the fix) into run1_final/, then print per-op
cumulative-time series for the paper figure and a compact outcome table.

Usage: python3 -I combine.py
"""
import json
from collections import defaultdict
from pathlib import Path

out = Path("run1_final"); out.mkdir(exist_ok=True)
rows = [json.loads(l) for l in open("run1/results.jsonl") if json.loads(l)["op"] != "maintenance_request"]
rows = [json.loads(l) for l in open("run1b/results.jsonl")] + rows
with open(out / "results.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")

ops = ["maintenance_request", "create_stocked_product", "stock_on_hand_report", "count_nonstocked_goods"]
series = {}
for op in ops:
    for arm in "AD":
        seq = sorted([r for r in rows if r["op"] == op and r["arm"] == arm],
                     key=lambda r: (r["version"], r["request"]))
        cum, pts = 0.0, [(0, 0.0)]
        for k, r in enumerate(seq, 1):
            cum += r["total_s"]; pts.append((k, round(cum, 1)))
        series[f"{op}|{arm}"] = {"points": pts,
                                 "outcomes": [r["outcome"] for r in seq],
                                 "modes": [r["mode"] for r in seq]}
json.dump(series, open(out / "cumulative_series.json", "w"), indent=1)

tab = defaultdict(lambda: defaultdict(int))
tok = defaultdict(lambda: [0, 0, 0])
for r in rows:
    tab[(r["op"], r["version"], r["arm"])][r["outcome"]] += 1
    tab[(r["op"], r["version"], r["arm"])]["time"] += r["total_s"]
    if r.get("llm"):
        u = r["llm"]["usage"]; t = tok[r["arm"]]
        t[0] += 1; t[1] += u.get("input_tokens", 0); t[2] += u.get("output_tokens", 0)
lines = []
for op in ops:
    for v in ["17", "18"]:
        for arm in "AD":
            d = tab[(op, v, arm)]
            lines.append(f"{op:24s} v{v} {arm}: ok={d['success']} silent={d['silent_failure']} "
                         f"loud={d['loud_failure']} time={d['time']:.1f}s")
lines.append(f"LLM sessions/input/output tokens: A={tok['A']} D={tok['D']}")
(out / "summary.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
for k, s in series.items():
    print(k, s["points"], s["modes"])
