"""Write-path differential for the extended scenario (scenario2.py).

For each step and version pair (v14 diffsrc/x14 vs v15 diffmig2/x15; v15 vs v16 diffmig2/x16) it fetches the
document, all its child tables (from the doctype's Table fields), and its rows in the Stock Ledger, GL Entry, and
Payment Ledger. For every column present in both versions it reports (a) populated in one version and empty in
the other, and (b) for numeric columns, a different total over the rows. Row-count differences are reported too.
Usage: python3 -I writediff2.py -> writediff2.json
"""
import json, subprocess
from pathlib import Path
HERE = Path(__file__).resolve().parent
SITES = {"14": ("erp14", "diffsrc.localhost", "x14"), "15": ("erp15", "diffmig2.localhost", "x15"),
         "16": ("erp16", "diffmig2.localhost", "x16")}
CLI = {"14": "mysql", "15": "mysql", "16": "mariadb"}
LEDGERS = ["Stock Ledger Entry", "GL Entry", "Payment Ledger Entry"]
IGNORE = {"name", "creation", "modified", "modified_by", "owner", "idx", "parent", "parenttype", "parentfield",
          "_user_tags", "_comments", "_assign", "_liked_by", "_seen", "posting_date", "posting_time", "posting_datetime",
          "voucher_no", "voucher_detail_no", "naming_series", "title", "amended_from", "fiscal_year", "to_rename",
          "lft", "rgt", "transaction_date", "due_date", "delivery_date", "schedule_date", "reference_date",
          "against_voucher", "against", "reference_name", "reference_no", "remarks", "user_remark", "order_id",
          "posting_datetime_creation_index", "per_billed", "per_delivered", "per_received"}
_db = {}

def db(v):
    if v not in _db:
        stack, site, _ = SITES[v]
        cfg = subprocess.run(["docker", "exec", f"{stack}-backend-1", "cat", f"sites/{site}/site_config.json"],
                             capture_output=True, text=True, check=True).stdout
        _db[v] = json.loads(cfg)["db_name"]
    return _db[v]

def rows(v, q):
    out = subprocess.run(["docker", "exec", "-i", f"{SITES[v][0]}-db-1", CLI[v], "-uroot", "-padmin", "-B", db(v)],
                         input=q, text=True, capture_output=True, check=True).stdout.splitlines()
    if not out:
        return []
    head = out[0].split("\t")
    return [dict(zip(head, l.split("\t"))) for l in out[1:]]

def children(v, doctype):
    return [r["options"] for r in rows(v, f"SELECT options FROM tabDocField WHERE parent='{doctype}' "
                                         "AND fieldtype IN ('Table','Table MultiSelect');")]

def populated(x):
    return x not in (None, "", "NULL", "0") and not (_num(x) == 0.0)

def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def fetch(v, step):
    s = json.loads((HERE / f"scenario2_{SITES[v][1]}_v{v}_{SITES[v][2]}.json").read_text())["steps"].get(step, {})
    if not s.get("ok") or not s.get("doctype") or s["doctype"] == "Item":
        return None
    dt, name = s["doctype"], s["result"]
    out = {dt: rows(v, f"SELECT * FROM `tab{dt}` WHERE name='{name}';")}
    for ch in children(v, dt):
        try:
            out[ch] = rows(v, f"SELECT * FROM `tab{ch}` WHERE parent='{name}';")
        except subprocess.CalledProcessError:  # child doctype declared but without a table in this version
            out[ch] = []
    for led in LEDGERS:
        cond = " AND is_cancelled=0" if led != "Payment Ledger Entry" else " AND delinked=0"
        out[led] = rows(v, f"SELECT * FROM `tab{led}` WHERE voucher_no='{name}'{cond};")
    return out

def compare(a, b, steps):
    diffs = []
    for step in steps:
        ra, rb = fetch(a, step), fetch(b, step)
        if ra is None or rb is None:
            if (ra is None) != (rb is None):
                diffs.append({"step": step, "kind": "step outcome differs"})
            continue
        for t in sorted(set(ra) | set(rb)):
            xa, xb = ra.get(t, []), rb.get(t, [])
            if len(xa) != len(xb):
                diffs.append({"step": step, "table": t, "kind": "row count", "old": len(xa), "new": len(xb)})
            if not xa or not xb:
                continue
            for c in sorted((set(xa[0]) & set(xb[0])) - IGNORE):
                va, vb = [r[c] for r in xa], [r[c] for r in xb]
                if any(map(populated, va)) != any(map(populated, vb)):
                    diffs.append({"step": step, "table": t, "column": c, "kind": "populated", "old": va[:3], "new": vb[:3]})
                    continue
                na, nb = [_num(x) for x in va], [_num(x) for x in vb]
                if all(x is not None for x in na + nb) and abs(sum(na) - sum(nb)) > 1e-6:
                    diffs.append({"step": step, "table": t, "column": c, "kind": "numeric total",
                                  "old": round(sum(na), 6), "new": round(sum(nb), 6)})
    return diffs

if __name__ == "__main__":
    steps = list(json.loads((HERE / "scenario2_diffsrc.localhost_v14_x14.json").read_text())["steps"])
    res = {"14->15": compare("14", "15", steps), "15->16": compare("15", "16", steps)}
    (HERE / "writediff2.json").write_text(json.dumps(res, indent=1))
    for k, r in res.items():
        print(f"== {k}: {len(r)} differences")
        for d in r:
            print(f"  {d['step']:24s} {d.get('table',''):28s} {d.get('column',''):34s} {d['kind']:14s} "
                  f"old={d.get('old')} new={d.get('new')}")
