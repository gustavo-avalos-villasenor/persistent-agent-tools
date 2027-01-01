"""Canary sensitivity by mutation analysis (no LLM).

The canary was designed after the 17->18 failure was observed, so its detection of that
failure is not evidence of sensitivity. Here we ask a design-independent question: of the
faults a set of generic mutation operators injects into correct agent-built tools, how many
does the canary acceptance check catch? Operators (applied one at a time, AST-level):
  drop_leaf   remove one 3-tuple leaf from a list literal of leaves (domain filter clause)
  flip_op     swap a domain comparison operator: '='<->'!=', 'in'<->'not in', '<'<->'>', ...
  negate_bool replace a boolean constant True<->False
  shift_num   replace an integer/float constant c by c+1
Each mutant is run (1) on the canary copy of the target version, judged by the canary
expectation (read tools) or the op's oracle on the canary (write tools), and (2) on the
production database, judged by the op's oracle. A mutant is a *relevant fault* if it is
wrong (or errors) in production; sensitivity = relevant faults caught by the canary /
relevant faults. False alarms = mutants correct in production but rejected by the canary.

Usage: python3 -I mutation_canary.py TOOLS_ROOT VERSION OUT_JSON
"""
import ast, copy, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import canary  # noqa: E402
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("h2", HERE.parent / "harness2.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

OPS_ = {"=": "!=", "!=": "=", "in": "not in", "not in": "in", "<": ">", ">": "<",
        "<=": ">=", ">=": "<=", "like": "not like", "ilike": "not ilike"}

def is_leaf(n):
    return (isinstance(n, ast.Tuple) and len(n.elts) == 3 and isinstance(n.elts[1], ast.Constant)
            and isinstance(n.elts[1].value, str) and n.elts[1].value in OPS_)

def mutants(src):
    tree = ast.parse(src)
    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.List) and sum(is_leaf(e) for e in node.elts) >= 1:
            for k, e in enumerate(node.elts):
                if is_leaf(e):
                    sites.append(("drop_leaf", node, k))
        if is_leaf(node):
            sites.append(("flip_op", node, None))
        if isinstance(node, ast.Constant) and isinstance(node.value, bool):
            sites.append(("negate_bool", node, None))
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool):
            sites.append(("shift_num", node, None))
    for idx, (kind, _, k) in enumerate(sites):
        t2 = ast.parse(src)
        s2 = []
        for node in ast.walk(t2):  # same traversal order -> same site index
            if isinstance(node, ast.List) and sum(is_leaf(e) for e in node.elts) >= 1:
                for kk, e in enumerate(node.elts):
                    if is_leaf(e):
                        s2.append(("drop_leaf", node, kk))
            if is_leaf(node):
                s2.append(("flip_op", node, None))
            if isinstance(node, ast.Constant) and isinstance(node.value, bool):
                s2.append(("negate_bool", node, None))
            elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and not isinstance(node.value, bool):
                s2.append(("shift_num", node, None))
        kind2, node, kk = s2[idx]
        if kind2 == "drop_leaf":
            del node.elts[kk]
        elif kind2 == "flip_op":
            node.elts[1].value = OPS_[node.elts[1].value]
        elif kind2 == "negate_bool":
            node.value = not node.value
        else:
            node.value = node.value + 1
        try:
            out = ast.unparse(t2)
        except Exception:
            continue
        line = getattr(node, "lineno", None)
        yield idx, kind2, line, out

def run_tool(wd, params, url, db):
    env = dict(os.environ, ODOO_URL=url, ODOO_DB=db, ODOO_USER="admin", ODOO_PASSWORD="admin")
    try:
        p = subprocess.run(["python3", "tool.py", json.dumps(params)], cwd=wd, env=env,
                           capture_output=True, text=True, timeout=60)
        res, parsed = h.parse_result(p.stdout)
        return (res if parsed else None), p.returncode
    except subprocess.TimeoutExpired:
        return None, "timeout"

def judge_canary(op, v, wd, tag):
    url = h.URLS[v]
    canary.reset(url)
    p = h.CANARY_PARAMS.get(op.key, {})
    p = dict(p, **({"title": p["title"] + tag} if "title" in p else {"name": p["name"] + tag} if "name" in p else {}))
    res, rc = run_tool(wd, p, url, "canary")
    if res is None:
        return False
    if op.key in h.CANARY_PARAMS:
        ok, _ = op.oracle(canary._x(url, "canary"), v, p, res)
        return ok
    exp = canary.EXPECT["count_nonstocked_goods" if op.key.startswith("count_nonstocked") else op.key]
    try:
        return abs(float(res) - exp) < 1e-6
    except (TypeError, ValueError):
        return False

def judge_prod(op, v, wd, tag, x):
    p = op.params(x, f"mut{tag}", 0)
    if "title" in p: p["title"] += " M"
    if "name" in p: p["name"] += " M"
    res, rc = run_tool(wd, p, h.URLS[v], "pilot")
    if res is None:
        return False
    try:
        ok, _ = op.oracle(x, v, p, res)
    except Exception:
        ok = False
    return ok

def main():
    root, v, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    x = h.odoo(h.URLS[v])
    rows = []
    for opdir in sorted(p for p in root.iterdir() if (p / "tool.py").exists()):
        op = h.OPS[opdir.name]
        src = (opdir / "tool.py").read_text()
        base_c = judge_canary(op, v, opdir, "-base")
        base_p = judge_prod(op, v, opdir, "base", x)
        print(f"{op.key}: original canary={base_c} prod={base_p}", flush=True)
        for idx, kind, line, msrc in mutants(src):
            with tempfile.TemporaryDirectory() as td:
                for f in opdir.iterdir():
                    if f.is_file():
                        shutil.copy(f, td)
                Path(td, "tool.py").write_text(msrc)
                tag = f"-{idx}"
                c = judge_canary(op, v, Path(td), tag)
                p = judge_prod(op, v, Path(td), f"{int(time.time()*1000)%100000}{idx}", x)
            rows.append({"op": op.key, "site": idx, "kind": kind, "line": line,
                         "canary_pass": c, "prod_correct": p})
            print(f"  {kind:11s} line {line}: canary={'pass' if c else 'REJECT'} prod={'ok' if p else 'WRONG'}", flush=True)
    relevant = [r for r in rows if not r["prod_correct"]]
    caught = [r for r in relevant if not r["canary_pass"]]
    false_alarm = [r for r in rows if r["prod_correct"] and not r["canary_pass"]]
    summary = {"version": v, "tools_root": str(root), "mutants": len(rows), "relevant_faults": len(relevant),
               "caught": len(caught), "sensitivity": round(len(caught) / len(relevant), 3) if relevant else None,
               "missed": [r for r in relevant if r["canary_pass"]], "false_alarms": len(false_alarm),
               "by_kind": {k: {"relevant": sum(1 for r in relevant if r["kind"] == k),
                               "caught": sum(1 for r in caught if r["kind"] == k)}
                           for k in ("drop_leaf", "flip_op", "negate_bool", "shift_num")}}
    json.dump({"summary": summary, "mutants": rows}, open(out, "w"), indent=1)
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main()
