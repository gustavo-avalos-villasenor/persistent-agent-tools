"""Compare canary verdicts on a vendor-migrated canary with the re-seeded canary and production.

For VERSION in 15, 16: the tool set current before repair (--pre semantics of run_erp.py) and after
repair is checked on site canarymig.localhost, whose data were seeded once on v14 and carried forward
by `bench migrate` (canary_migrate.sh). Each check batch restores canary_mig_vVERSION.sql first, so
write checks never see leftovers. Recorded verdicts of the re-seeded canary and production outcomes
are read from results/vVERSION[_pre].json. No production call is made.
Usage: python3 -I compare_migrated_canary.py  -> results/migrated_canary.json
"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "tools"))
import canary_erp as C
import run_erp as R

SITE = "canarymig.localhost"
DUMPCLI = {"15": "mysql", "16": "mariadb"}

def reset_migrated(v):
    cfg = subprocess.run(["docker", "exec", f"erp{v}-backend-1", "cat", f"sites/{SITE}/site_config.json"],
                         capture_output=True, text=True, check=True).stdout
    db = json.loads(cfg)["db_name"]
    sql = (HERE / f"canary_mig_v{v}.sql").read_text()
    subprocess.run(["docker", "exec", "-i", f"erp{v}-db-1", DUMPCLI[v], "-uroot", "-padmin", db],
                   input=sql, text=True, check=True, capture_output=True)
    subprocess.run(["docker", "exec", f"erp{v}-backend-1", "bench", "--site", SITE, "clear-cache"],
                   check=True, capture_output=True)

def main():
    C.SITE = SITE           # check_all and run_tool target the migrated canary site
    C.reset = reset_migrated
    _client = C.client      # client()'s default site was bound at import time
    C.client = lambda v, site=SITE: _client(v, site)
    out = []
    for v in ("15", "16"):
        for pre in (True, False):
            dirs, tv = {}, {}
            for op in C.READS + C.WRITES:
                tv[op], dirs[op] = R.current_tool(op, v, pre)
            mig = C.check_all(dirs, v)
            recorded = {r["op"]: r for r in json.load(open(HERE / "results" / f"v{v}{'_pre' if pre else ''}.json"))}
            for op in C.READS + C.WRITES:
                rec = recorded[op]
                row = {"version": v, "phase": "pre_repair" if pre else "post_repair", "op": op,
                       "tool_version": tv[op], "recorded_tool_version": rec["tool_version"],
                       "migrated_canary": "pass" if mig[op][0] else "flag", "migrated_msg": mig[op][1],
                       "reseeded_canary": rec["canary"], "production": rec["outcome"]}
                row["agree_with_reseeded"] = row["migrated_canary"] == row["reseeded_canary"]
                row["agree_with_production"] = (row["migrated_canary"] == "pass") == (row["production"] == "correct")
                out.append(row)
                print(f"v{v} {row['phase']:11s} {op:24s} migrated={row['migrated_canary']:4s} "
                      f"reseeded={row['reseeded_canary']:4s} prod={row['production']:7s} {mig[op][1]}")
    json.dump(out, open(HERE / "results" / "migrated_canary.json", "w"), indent=1)
    n = len(out)
    print(f"agreement with re-seeded canary: {sum(r['agree_with_reseeded'] for r in out)}/{n}; "
          f"with production: {sum(r['agree_with_production'] for r in out)}/{n}")

if __name__ == "__main__":
    main()
