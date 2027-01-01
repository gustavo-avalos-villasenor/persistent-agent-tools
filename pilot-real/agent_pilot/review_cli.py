"""Timed human review of agent-built tools (the human-review term of the ledger).

For every tool version the agent built or repaired in the given runs, shows the
request it was built for, tool.py, contract.json and the automatic check results,
then asks the reviewer to approve or reject. Wall-clock review time per tool is
recorded from the moment the tool is shown until the decision is entered.

Usage (run it yourself, interactively):
    python3 -I review_cli.py run3 [run2 ...]  [--reviewer NAME] [--role ROLE]
Results are appended to human_review.csv next to this script; already-reviewed
tool versions are skipped, so the session can be interrupted and resumed.
"""
import argparse, csv, datetime, json, os, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "human_review.csv"
FIELDS = ["reviewed_at", "reviewer", "role", "run", "artifact", "op", "version", "mode",
          "decision", "seconds", "notes"]

def artifacts(run):
    rows = [json.loads(l) for l in open(HERE / run / "results.jsonl")]
    for r in rows:
        if r["arm"] != "D" or r.get("mode") in (None, "tool"):
            continue
        rid = f"v{r['version']}_{r['op']}_{r['request']}"
        d = HERE / run / "logs" / f"D_{rid}_{r['mode']}_artifacts"
        if (d / "tool.py").exists():
            yield r, d

def done():
    if not OUT.exists():
        return set()
    return {(row["run"], row["artifact"]) for row in csv.DictReader(open(OUT))}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--reviewer", default=os.environ.get("USER", "reviewer"))
    ap.add_argument("--role", default="operator")
    a = ap.parse_args()
    seen = done()
    new = not OUT.exists()
    with open(OUT, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        queue = [(run, r, d) for run in a.runs for r, d in artifacts(run) if (run, d.name) not in seen]
        print(f"{len(queue)} tool versions to review. Ctrl-C to stop; progress is saved.\n")
        for k, (run, r, d) in enumerate(queue, 1):
            os.system("clear")
            print(f"[{k}/{len(queue)}] {run} | {r['op']} | Odoo {r['version']} | {r['mode']}")
            print(f"Request params: {json.dumps(r['params'])}")
            if r.get("contract_problems"):
                print(f"Contract problems that triggered this: {r['contract_problems']}")
            for c in (r.get("admission_checks") or []):
                print(f"Acceptance check: {'PASS' if c['ok'] else 'FAIL'} {c['msg'][:200]}")
            print("\n----- contract.json -----")
            print((d / "contract.json").read_text() if (d / "contract.json").exists() else "(missing)")
            print("----- tool.py -----")
            print((d / "tool.py").read_text())
            t0 = time.time()
            dec = ""
            while dec not in ("a", "r"):
                dec = input("\nApprove (a) or reject (r)? ").strip().lower()
            secs = round(time.time() - t0, 1)
            notes = input("Notes (optional): ").strip()
            w.writerow({"reviewed_at": datetime.datetime.now().isoformat(timespec="seconds"),
                        "reviewer": a.reviewer, "role": a.role, "run": run, "artifact": d.name,
                        "op": r["op"], "version": r["version"], "mode": r["mode"],
                        "decision": "approve" if dec == "a" else "reject", "seconds": secs, "notes": notes})
            f.flush()
    print(f"\nSaved to {OUT}")

if __name__ == "__main__":
    main()
