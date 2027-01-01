"""Migration differential for Odoo 17 -> 18 (OpenUpgrade): which stored values changed in existing records?

Builds a scratch database `oudiff` on the db18 server with schema a = ou_ref17 (copy of 17) and schema b =
ou_mig18 (migrated), then for each table present in both with an `id` column and each common column (bookkeeping
columns excluded), counts rows matched by id whose value differs (compared as text). Also lists columns added and
removed. Usage: python3 -I rowdiff_odoo.py [--load] [--1819] -> rowdiff_odoo.json
"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
P1819 = "--1819" in sys.argv  # 18 -> 19: db19 server, ou_ref18 vs ou_mig19
DBC = "adaptpilot-db19-1" if P1819 else "adaptpilot-db18-1"
SRC_A, SRC_B = ("ou_ref18", "ou_mig19") if P1819 else ("ou_ref17", "ou_mig18")
OUT = "rowdiff_odoo_1819.json" if P1819 else "rowdiff_odoo.json"
IGNORE = {"id", "write_date", "write_uid", "create_date", "create_uid", "message_main_attachment_id"}
SKIP_PREFIX = ("ir_", "bus_", "base_", "res_users", "res_groups", "web_", "mail_", "auth_", "iap_", "sms_",
               "snailmail_", "digest_", "res_lang", "res_country", "res_currency", "spreadsheet", "html_",
               "rule_group", "wizard_", "change_password", "base_import", "privacy_", "portal_", "report_", "uom_category")

def psql(q, db="oudiff"):
    return subprocess.run(["docker", "exec", "-i", DBC, "psql", "-U", "odoo", "-d", db, "-tA", "-F", "\t"],
                          input=q, text=True, capture_output=True, check=True).stdout

def sh(*a, **kw):
    return subprocess.run(list(a), capture_output=True, check=True, **kw)

def load():
    sh("docker", "exec", DBC, "dropdb", "-U", "odoo", "--if-exists", "oudiff")
    sh("docker", "exec", DBC, "createdb", "-U", "odoo", "oudiff")
    for src, schema in ((SRC_A, "a"), (SRC_B, "b")):
        dump = sh("docker", "exec", DBC, "pg_dump", "-U", "odoo", "-n", "public", "-O", "-x", src).stdout
        psql("DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;")
        subprocess.run(["docker", "exec", "-i", DBC, "psql", "-U", "odoo", "-d", "oudiff", "-q"], input=dump,
                       capture_output=True, check=False)
        psql(f"ALTER SCHEMA public RENAME TO {schema}; CREATE SCHEMA public;")

def cols(schema):
    out = {}
    for line in psql(f"SELECT table_name, column_name FROM information_schema.columns WHERE table_schema='{schema}';").splitlines():
        t, c = line.split("\t")
        out.setdefault(t, set()).add(c)
    return out

def main():
    if "--load" in sys.argv:
        load()
    ca, cb = cols("a"), cols("b")
    changed, schema = [], []
    for t in sorted(set(ca) & set(cb)):
        if t.startswith(SKIP_PREFIX) or "id" not in ca[t] or "id" not in cb[t]:
            continue
        n = int(psql(f'SELECT COUNT(*) FROM a."{t}" x JOIN b."{t}" y USING(id);').strip() or 0)
        if not n:
            continue
        added, removed = sorted(cb[t] - ca[t]), sorted(ca[t] - cb[t])
        if added or removed:
            schema.append({"table": t, "matched_rows": n, "added": added, "removed": removed})
        common = sorted((ca[t] & cb[t]) - IGNORE)
        if not common:
            continue
        parts = ",".join(f'SUM(CASE WHEN x."{c}"::text IS DISTINCT FROM y."{c}"::text THEN 1 ELSE 0 END)' for c in common)
        vals = psql(f'SELECT {parts} FROM a."{t}" x JOIN b."{t}" y USING(id);').strip().split("\t")
        for c, k in zip(common, vals):
            if k and int(k):
                ex = psql(f'SELECT x.id, x."{c}"::text, y."{c}"::text FROM a."{t}" x JOIN b."{t}" y USING(id) '
                          f'WHERE x."{c}"::text IS DISTINCT FROM y."{c}"::text LIMIT 3;').strip().splitlines()
                hist = psql(f'SELECT x."{c}"::text, y."{c}"::text, COUNT(*) FROM a."{t}" x JOIN b."{t}" y USING(id) '
                            f'WHERE x."{c}"::text IS DISTINCT FROM y."{c}"::text GROUP BY 1,2 ORDER BY 3 DESC LIMIT 5;').strip().splitlines()
                changed.append({"table": t, "column": c, "rows_changed": int(k), "matched_rows": n,
                                "examples": [e.split("\t") for e in ex], "top_transitions": [h.split("\t") for h in hist]})
    res = {"changed_values": changed, "schema_changes": schema}
    (HERE / OUT).write_text(json.dumps(res, indent=1))
    print(f"{len(changed)} changed columns; {len(schema)} tables with schema changes")
    for c in changed:
        print(f"  {c['table']}.{c['column']}: {c['rows_changed']}/{c['matched_rows']}  {c['top_transitions'][:3]}")

if __name__ == "__main__":
    main()
