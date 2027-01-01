"""Build Study 2 stimuli from real pilot logs (run4, Odoo 18, maintenance request).

cold        : A's session for request 2 (fresh agent, full discovery), shown as the actual
              sequence of commands the agent ran with their order, plus its total time.
converged   : D's handling of the same request (router + validated tool), total time.
trajectory  : the cold stimulus followed by the measured cumulative-time curve of the
              same operation in replicate 3 (A vs D+), as an HTML/SVG chart.
Output: stimuli/*.html (self-contained). Commands are shown verbatim but truncated;
credentials are environment variables and never appear in logs.
Usage: python3 -I make_stimuli.py
"""
import html, json
from pathlib import Path

P = Path(__file__).resolve().parent.parent / "agent_pilot"
OUT = Path(__file__).resolve().parent / "stimuli"; OUT.mkdir(exist_ok=True)
rows = [json.loads(l) for l in open(P / "run4/results.jsonl")]
get = lambda arm: next(r for r in rows if r["op"] == "maintenance_request" and r["version"] == "18"
                       and r["request"] == 1 and r["arm"] == arm)
A, D = get("A"), get("D")
REQUEST = ("Register a corrective maintenance request titled 'Inspection' for the equipment "
           "'Conveyor C-204' with priority 1.")

def commands(path):
    cmds = []
    for l in open(path):
        try:
            ev = json.loads(l)
        except ValueError:
            continue
        it = ev.get("item", {})
        if ev.get("type") == "item.completed" and it.get("type") == "command_execution":
            c = it.get("command", "").replace("\n", " ")
            cmds.append(c if len(c) < 160 else c[:157] + "...")
    return cmds

STYLE = ("<style>body{font-family:system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px;"
         "color:#1d2933}.req{background:#f2f6f8;border-left:4px solid #214d68;padding:10px 14px}"
         "ol{font-family:ui-monospace,monospace;font-size:13px}.t{font-size:22px;font-weight:600}"
         "</style>")

def page(name, body):
    (OUT / f"{name}.html").write_text(f"<!doctype html><meta charset=utf-8><title>{name}</title>{STYLE}{body}")

cold_cmds = commands(P / "run4/logs/A_v18_maintenance_request_1.events.jsonl")
cold_body = (f"<p class=req><b>Operator request:</b> {html.escape(REQUEST)}</p>"
             f"<p>The AI agent had not used this system before. Steps it took:</p><ol>"
             + "".join(f"<li>{html.escape(c)}</li>" for c in cold_cmds) +
             f"</ol><p class=t>Done in {A['total_s']:.0f} seconds.</p>")
page("cold", cold_body)
page("converged", f"<p class=req><b>Operator request:</b> {html.escape(REQUEST)}</p>"
     "<p>The AI agent had built and validated a tool for this kind of request earlier. Steps it took:</p>"
     "<ol><li>Matched the request to the tool it had built for registering maintenance requests</li>"
     "<li>Ran the tool</li></ol>"
     f"<p class=t>Done in {D['total_s']:.0f} seconds.</p>")
# trajectory: replicate 3 maintenance curves (measured)
r3 = [json.loads(l) for l in open(P / "run3/results.jsonl")]
def cum(arm):
    s, out = 0.0, [0.0]
    for r in sorted([r for r in r3 if r["op"] == "maintenance_request" and r["arm"] == arm],
                    key=lambda r: (r["version"], r["request"])):
        s += r["total_s"]; out.append(s)
    return out
a, d = cum("A"), cum("D")
W, H, M = 520, 260, 40
mx, my = len(a) - 1, max(a) * 1.1
pt = lambda i, v: f"{M + i * (W - 2*M) / mx:.1f},{H - M - v * (H - 2*M) / my:.1f}"
svg = (f"<svg viewBox='0 0 {W} {H}' width=100%><polyline fill=none stroke=#6b7780 stroke-dasharray=5,4 "
       f"stroke-width=2 points='{' '.join(pt(i, v) for i, v in enumerate(a))}'/>"
       f"<polyline fill=none stroke=#214d68 stroke-width=3 points='{' '.join(pt(i, v) for i, v in enumerate(d))}'/>"
       f"<text x={M} y=20 font-size=13 fill=#6b7780>- - agent starting cold every time</text>"
       f"<text x={M} y=38 font-size=13 fill=#214d68>— agent that built a tool on request 1</text>"
       f"<text x={W/2-40} y={H-6} font-size=12>requests (1 to {mx})</text>"
       f"<text x=4 y={H/2} font-size=12 transform='rotate(-90 12 {H/2})'>total seconds</text></svg>")
page("trajectory", cold_body + "<hr><p>Measured total time over the next requests of the same kind:</p>" + svg)
json.dump({"cold_s": A["total_s"], "converged_s": D["total_s"], "cold_commands": len(cold_cmds),
           "trajectory_A": a, "trajectory_D": d}, open(OUT / "stimuli_meta.json", "w"), indent=1)
print("stimuli written:", sorted(p.name for p in OUT.iterdir()))
