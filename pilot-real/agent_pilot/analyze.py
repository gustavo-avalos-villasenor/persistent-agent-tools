"""Summarize a harness run: outcomes, cumulative time and tokens per arm.

Usage: python3 -I analyze.py RUN_DIR
Writes RUN_DIR/summary.json and RUN_DIR/summary.md.
"""
import json, sys
from collections import defaultdict
from pathlib import Path

run = Path(sys.argv[1])
rows = [json.loads(l) for l in open(run / "results.jsonl")]

def tok(r):
    u = (r.get("llm") or {}).get("usage") or {}
    return u.get("input_tokens", 0), u.get("cached_input_tokens", 0), u.get("output_tokens", 0)

agg = defaultdict(lambda: {"n": 0, "success": 0, "silent_failure": 0, "loud_failure": 0,
                           "time_s": 0.0, "llm_sessions": 0, "input_tokens": 0,
                           "cached_input_tokens": 0, "output_tokens": 0})
for r in rows:
    for key in [(r["arm"], "all", "all"), (r["arm"], r["version"], "all"), (r["arm"], r["version"], r["op"])]:
        a = agg[key]
        a["n"] += 1; a[r["outcome"]] += 1; a["time_s"] += r["total_s"]
        if r.get("llm"):
            a["llm_sessions"] += 1
            i, c, o = tok(r); a["input_tokens"] += i; a["cached_input_tokens"] += c; a["output_tokens"] += o

# per-op cumulative time curve (request order) for each arm
curves = defaultdict(list)
for r in rows:
    curves[(r["op"], r["arm"])].append((r["version"], r["request"], r["total_s"], r["mode"], r["outcome"]))

lines = ["| Arm | Version | Operation | n | success | silent | loud | time (s) | LLM sessions | output tokens |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for (arm, v, op), a in sorted(agg.items()):
    lines.append(f"| {arm} | {v} | {op} | {a['n']} | {a['success']} | {a['silent_failure']} | "
                 f"{a['loud_failure']} | {a['time_s']:.1f} | {a['llm_sessions']} | {a['output_tokens']} |")
lines += ["", "## Per-request trace", "", "| Op | Arm | v | r | mode | outcome | time (s) |", "|---|---|---|---|---|---|---|"]
for (op, arm), seq in sorted(curves.items()):
    for v, i, t, mode, oc in seq:
        lines.append(f"| {op} | {arm} | {v} | {i} | {mode} | {oc} | {t:.1f} |")
(run / "summary.md").write_text("\n".join(lines) + "\n")
json.dump({"|".join(k): v for k, v in agg.items()}, open(run / "summary.json", "w"), indent=1)
print("\n".join(lines))
