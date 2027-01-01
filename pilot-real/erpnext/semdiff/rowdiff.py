"""Migration differential: which stored values did the vendor upgrade change in existing records?

Loads src_v14.sql, mig_v15.sql, mig_v16.sql into scratch databases semdiff_v14/15/16 on the erp16 MariaDB
server, then, for every table present in both versions of a transition and every column present in
both, counts rows (matched by primary key `name`) whose value differs. Bookkeeping columns are ignored.
Schema-only differences (added/removed columns) are listed separately.
Usage: python3 -I rowdiff.py [--load] [--set2]  -> rowdiff.json
"""
import json, subprocess, sys
SET = "2" if "--set2" in sys.argv else ""  # --set2: extended scenario dumps (src2_v14, mig2_v15, mig2_v16)
from pathlib import Path
HERE = Path(__file__).resolve().parent
DBC = "erp16-db-1"
IGNORE = {"modified", "modified_by", "_user_tags", "_comments", "_assign", "_liked_by", "_seen", "idx",
          "creation", "owner"}
SYSTEM_PREFIXES = ("tabDocField", "tabDocType", "tabDocPerm", "tabCustom", "tabProperty Setter", "tabPatch Log",
                   "tabSingles", "tabWorkspace", "tabReport", "tabPage", "tabWeb ", "tabForm Tour", "tabHas Role",
                   "tabRole", "tabModule", "tabNavbar", "tabPrint", "tabDashboard", "tabNumber Card", "tabOnboarding",
                   "tabModule Onboarding", "tabTranslation", "tabSessions", "tabError Log", "tabScheduled Job",
                   "tabInstalled Application", "tabVersion", "tabActivity Log", "tabAccess Log", "tabDefaultValue",
                   "tabUser", "tabPortal", "tabSystem", "tabDeleted Document", "tabFile", "tabComment",
                   "tabRoute History", "tabPrepared Report", "tabNotification", "tabList View", "tabDesktop",
                   "tabSidebar", "tabWebsite", "tabHelp", "tabBlock Module", "tabEmail", "tabCommunication",
                   "tabRQ", "tabServer Script", "tabClient Script", "tabSearch", "tabLanguage", "tabCountry",
                   "tabCurrency", "tabUOM", "tabIndustry", "tabSales Stage", "tabGlobal Search", "tabDocShare",
                   "tabWorkflow", "tabNote", "tabToDo", "tabEvent", "tabKanban", "tabDashboard Chart")

def sql(q, db=None):
    cmd = ["docker", "exec", "-i", DBC, "mariadb", "-uroot", "-padmin", "-N", "-B"] + ([db] if db else [])
    return subprocess.run(cmd, input=q, text=True, capture_output=True, check=True).stdout

def load():
    for v, f in (("14", f"src{SET}_v14.sql"), ("15", f"mig{SET}_v15.sql"), ("16", f"mig{SET}_v16.sql")):
        sql(f"DROP DATABASE IF EXISTS semdiff{SET}_v{v}; CREATE DATABASE semdiff{SET}_v{v} CHARACTER SET utf8mb4;")
        subprocess.run(["docker", "exec", "-i", DBC, "mariadb", "-uroot", "-padmin", f"semdiff{SET}_v{v}"],
                       stdin=open(HERE / f, "rb"), check=True, capture_output=True)

def columns(db):
    out = {}
    for line in sql(f"SELECT table_name, column_name FROM information_schema.columns WHERE table_schema='{db}';").splitlines():
        t, c = line.split("\t")
        out.setdefault(t, set()).add(c)
    return out

def transition(a, b):
    ca, cb = columns(f"semdiff{SET}_v{a}"), columns(f"semdiff{SET}_v{b}")
    changed, schema = [], []
    for t in sorted(set(ca) & set(cb)):
        if t.startswith(SYSTEM_PREFIXES) or "name" not in ca[t] or "name" not in cb[t]:
            continue
        common = sorted((ca[t] & cb[t]) - IGNORE - {"name"})
        added, removed = sorted(cb[t] - ca[t]), sorted(ca[t] - cb[t])
        n = int(sql(f"SELECT COUNT(*) FROM semdiff{SET}_v{a}.`{t}` x JOIN semdiff{SET}_v{b}.`{t}` y USING(name);").strip() or 0)
        if n == 0:
            continue
        if added or removed:
            schema.append({"table": t, "matched_rows": n, "added": added, "removed": removed})
        if not common:
            continue
        parts = ",".join(f"SUM(NOT (x.`{c}` <=> y.`{c}`))" for c in common)
        vals = sql(f"SELECT {parts} FROM semdiff{SET}_v{a}.`{t}` x JOIN semdiff{SET}_v{b}.`{t}` y USING(name);").strip().split("\t")
        for c, k in zip(common, vals):
            k = int(k) if k not in ("NULL", "") else 0
            if k:
                ex = sql(f"SELECT x.name, x.`{c}`, y.`{c}` FROM semdiff{SET}_v{a}.`{t}` x JOIN semdiff{SET}_v{b}.`{t}` y USING(name) "
                         f"WHERE NOT (x.`{c}` <=> y.`{c}`) LIMIT 3;").strip().splitlines()
                changed.append({"table": t, "column": c, "rows_changed": k, "matched_rows": n,
                                "examples": [e.split("\t") for e in ex]})
    return {"changed_values": changed, "schema_changes": schema}

if __name__ == "__main__":
    if "--load" in sys.argv:
        load()
    res = {"14->15": transition("14", "15"), "15->16": transition("15", "16")}
    (HERE / f"rowdiff{SET}.json").write_text(json.dumps(res, indent=1, default=str))
    for k, r in res.items():
        print(f"== {k}: {len(r['changed_values'])} changed columns, {len(r['schema_changes'])} tables with schema changes")
        for c in r["changed_values"]:
            print(f"  {c['table']}.{c['column']}: {c['rows_changed']}/{c['matched_rows']}  e.g. {c['examples'][:2]}")
