"""Write-path differential: does the same business operation store its data differently after an upgrade?

For each step of scenario.py run on v14 (diffsrc, tag t14b) and on the migrated sites of v15/v16 (diffmig,
tags t15/t16), fetch the rows it wrote -- parent document, item rows, Stock Ledger Entries -- and compare,
for every column present in both versions, whether it is populated (non-empty, non-zero). A column that was
populated in v14 and is empty after the upgrade (or vice versa) is a place where a tool that reads it with the
old meaning gets a different answer without any error.
Usage: python3 -I writediff.py -> writediff.json
"""
import json, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
SITES = {"14": ("erp14", "diffsrc.localhost", "t14b"), "15": ("erp15", "diffmig.localhost", "t15"),
         "16": ("erp16", "diffmig.localhost", "t16")}
CLI = {"14": "mysql", "15": "mysql", "16": "mariadb"}
IGNORE = {"name", "creation", "modified", "modified_by", "owner", "idx", "parent", "_user_tags", "_comments",
          "_assign", "_liked_by", "_seen", "posting_date", "posting_time", "posting_datetime", "voucher_no",
          "voucher_detail_no", "naming_series", "title", "amended_from", "fiscal_year", "to_rename"}
DOCS = {"batch_receipt": ("Stock Entry", "Stock Entry Detail"), "batch_issue": ("Stock Entry", "Stock Entry Detail"),
        "serial_receipt": ("Stock Entry", "Stock Entry Detail"),
        "purchase_receipt": ("Purchase Receipt", "Purchase Receipt Item"),
        "delivery_note": ("Delivery Note", "Delivery Note Item")}

def db(v):
    stack, site, _ = SITES[v]
    cfg = subprocess.run(["docker", "exec", f"{stack}-backend-1", "cat", f"sites/{site}/site_config.json"],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(cfg)["db_name"]

def rows(v, q):
    stack = SITES[v][0]
    out = subprocess.run(["docker", "exec", "-i", f"{stack}-db-1", CLI[v], "-uroot", "-padmin", "-B", db(v)],
                         input=q, text=True, capture_output=True, check=True).stdout.splitlines()
    if not out:
        return []
    head = out[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in out[1:]]

def populated(x):
    return x not in (None, "", "NULL", "0", "0.0", "0.000000000", "0.000")

def scenario(v):
    _, site, tag = SITES[v]
    return json.loads((HERE / f"scenario_{site}_v{v}_{tag}.json").read_text())["steps"]

def fetch(v, step):
    name = scenario(v)[step]["result"]
    parent, child = DOCS[step]
    return {parent: rows(v, f"SELECT * FROM `tab{parent}` WHERE name='{name}';"),
            child: rows(v, f"SELECT * FROM `tab{child}` WHERE parent='{name}';"),
            "Stock Ledger Entry": rows(v, f"SELECT * FROM `tabStock Ledger Entry` WHERE voucher_no='{name}' AND is_cancelled=0;")}

def compare(a, b):
    out = []
    for step in DOCS:
        ra, rb = fetch(a, step), fetch(b, step)
        for table in ra:
            if not ra[table] or not rb[table]:
                if bool(ra[table]) != bool(rb[table]):
                    out.append({"step": step, "table": table, "column": "(rows)", "v_old": len(ra[table]), "v_new": len(rb[table])})
                continue
            common = (set(ra[table][0]) & set(rb[table][0])) - IGNORE
            for c in sorted(common):
                pa = [populated(r[c]) for r in ra[table]]
                pb = [populated(r[c]) for r in rb[table]]
                if any(pa) != any(pb):
                    out.append({"step": step, "table": table, "column": c,
                                "old": [r[c] for r in ra[table]][:3], "new": [r[c] for r in rb[table]][:3]})
    return out

if __name__ == "__main__":
    res = {"14->15": compare("14", "15"), "15->16": compare("15", "16")}
    (HERE / "writediff.json").write_text(json.dumps(res, indent=1))
    for k, r in res.items():
        print(f"== {k}: {len(r)} populated-ness differences")
        for d in r:
            print(f"  {d['step']:16s} {d['table']:22s} {d['column']:28s} old={d.get('old', d.get('v_old'))} new={d.get('new', d.get('v_new'))}")
