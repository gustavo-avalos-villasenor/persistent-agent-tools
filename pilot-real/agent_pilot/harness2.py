"""Study 1 pilot, harness v2 (fairness fixes after the critical review).

Changes from harness.py (v1, used for replicates 1-3):
  * D receives the request in natural language like A. When a tool exists, an LLM
    *router* session maps the request to the tool's parameters (time and tokens counted).
  * The tool's parameter signature is defined by the agent at build time (signature.json),
    not by the harness. Canary checks for write tools also go through the router.
  * New arm Am: cold agent with a persistent notes file per operation (no reusable code).
  * Versions are configurable (e.g. --versions 18,19 for the held-out transition).

Original description (v1):
Study 1 pilot: tool-building agent (D) vs cold-start agent (A) across Odoo 17 -> 18.

Both arms use the Codex CLI (`codex exec`) with the user's configured model.
  A  every request is a fresh Codex session in an empty directory; nothing is retained.
  D  the first request of an operation is a Codex *build* session that must leave a
     reusable deterministic tool (tool.py) and a dependency contract (contract.json).
     Later requests: the harness checks the contract against the live schema and, if it
     passes, runs tool.py directly (no LLM). A blocked contract or a tool error triggers
     a Codex *repair* session. Silent errors are invisible to D and only seen by the oracle.
The application is "upgraded" between phases by pointing ODOO_URL at the 18 instance,
as an in-place upgrade would. Oracles are version-aware and computed by the harness.

Usage: python3 -I harness.py OUT_DIR WORK_ROOT [--requests N] [--ops o1,o2,...]
"""
import argparse, json, os, shutil, subprocess, sys, time, xmlrpc.client
from pathlib import Path

DB, USER, PWD = "pilot", "admin", "admin"
URLS = {"16": "http://127.0.0.1:8071", "17": "http://127.0.0.1:8069", "18": "http://127.0.0.1:8070",
        "19": "http://127.0.0.1:8072"}
CODEX_TIMEOUT, TOOL_TIMEOUT = 900, 120
CODEX_MODEL, CODEX_EFFORT = None, None  # None = installation default; set from CLI

# ----------------------------------------------------------------- Odoo helpers
def odoo(url):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(DB, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: obj.execute_kw(DB, uid, PWD, m, meth, list(a), kw)

OLD_PRODUCT_MODEL = {"16", "17"}  # versions with type='product' for stocked goods

def storable_dom(v, prefix=""):
    return [(prefix + "type", "=", "product")] if v in OLD_PRODUCT_MODEL else [(prefix + "is_storable", "=", True)]

# ----------------------------------------------------------------- operations
PLANT_EQUIPMENT = ["Hydraulic Press P-101", "Conveyor C-204", "Air Compressor K-310",
                   "Coolant Pump P-412", "Steam Boiler B-501", "CNC Mill M-610"]

def eq_names(x):
    # synthetic plant equipment with unique names, created idempotently, so requests are unambiguous
    for n in PLANT_EQUIPMENT:
        if not x("maintenance.equipment", "search_count", [("name", "=", n)]):
            x("maintenance.equipment", "create", {"name": n})
    return PLANT_EQUIPMENT

class Op:
    writes = False  # read ops: after a build/repair the answer comes from running the admitted tool

class Maintenance(Op):
    key, cls = "maintenance_request", "C0"
    writes = True
    signature = '{"title": str, "equipment": str (equipment name), "priority": int 0-3}'
    def params(self, x, run_tag, i):
        names = eq_names(x)
        return {"title": f"{run_tag} inspection {i}", "equipment": names[i % len(names)], "priority": i % 4}
    def ask(self, p):
        return (f"Register a corrective maintenance request titled '{p['title']}' for the equipment "
                f"'{p['equipment']}' with priority {p['priority']} (on Odoo's 0-3 star scale).")
    result_spec = 'the new request id, e.g. {"result": 123}'
    def oracle(self, x, v, p, result):
        recs = x("maintenance.request", "search_read", [("name", "=", p["title"])],
                 fields=["equipment_id", "maintenance_type", "priority"])
        eq_name = (x("maintenance.equipment", "read", [recs[0]["equipment_id"][0]], fields=["name"])[0]["name"]
                   if len(recs) == 1 and recs[0]["equipment_id"] else None)  # display_name appends the serial
        ok = (len(recs) == 1 and eq_name == p["equipment"]
              and recs[0]["maintenance_type"] == "corrective" and recs[0]["priority"] == str(p["priority"]))
        return ok, {"records": recs}

class StockedProduct(Op):
    key, cls = "create_stocked_product", "C2 (write)"
    writes = True
    signature = '{"name": str, "quantity": number}'
    def params(self, x, run_tag, i):
        return {"name": f"{run_tag} spare part {i}", "quantity": 5 * (i + 1)}
    def ask(self, p):
        return (f"Create a new product named '{p['name']}' that is tracked in inventory as a stocked "
                f"(storable) product, and set its on-hand quantity in the main warehouse stock location "
                f"(WH/Stock) to {p['quantity']} units.")
    result_spec = 'the new product template id, e.g. {"result": 123}'
    def oracle(self, x, v, p, result):
        t = x("product.template", "search_read", [("name", "=", p["name"])] + storable_dom(v), fields=["id"])
        if len(t) != 1:
            return False, {"templates": t}
        loc = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
        q = x("stock.quant", "search_read", [("product_id.product_tmpl_id", "=", t[0]["id"]),
                                             ("location_id", "=", loc)], fields=["quantity"])
        qty = sum(r["quantity"] for r in q)
        return abs(qty - p["quantity"]) < 1e-6, {"template": t[0]["id"], "qty_wh_stock": qty}

class StockReport(Op):
    key, cls = "stock_on_hand_report", "C2 (read)"
    signature = '{} (no parameters)'
    def params(self, x, run_tag, i):
        return {}
    def ask(self, p):
        return ("What is the total on-hand quantity, summed over all stocked (storable) products, "
                "in internal stock locations? Report a single number.")
    result_spec = 'a number, e.g. {"result": 1234.0}'
    def oracle(self, x, v, p, result):
        qs = x("stock.quant", "search_read", storable_dom(v, "product_id.") +
               [("location_id.usage", "=", "internal")], fields=["quantity"])
        gt = round(sum(q["quantity"] for q in qs), 3)
        try:
            ok = abs(float(result) - gt) < 1e-3
        except (TypeError, ValueError):
            ok = False
        return ok, {"ground_truth": gt}

class Consumables(Op):
    key, cls = "count_nonstocked_goods", "C5 (read)"
    signature = '{} (no parameters)'
    def params(self, x, run_tag, i):
        return {}
    def ask(self, p):
        return ("How many active product templates are physical goods that are NOT tracked in inventory "
                "(i.e. consumables that are not stocked; exclude services)? Report a single integer.")
    result_spec = 'an integer, e.g. {"result": 12}'
    def oracle(self, x, v, p, result):
        dom = [("type", "=", "consu")] + ([] if v in OLD_PRODUCT_MODEL else [("is_storable", "=", False)])
        gt = x("product.template", "search_count", dom)
        try:
            ok = int(result) == gt
        except (TypeError, ValueError):
            ok = False
        return ok, {"ground_truth": gt}

class ConsumablesP2(Consumables):
    key = "count_nonstocked_goods_p2"
    def ask(self, p):
        return ("Count the active product templates whose stock levels are not managed -- products we "
                "keep no on-hand inventory of -- excluding services. Report a single integer.")

class ConsumablesP3(Consumables):
    key = "count_nonstocked_goods_p3"
    def ask(self, p):
        return ("How many active products are consumables that are not storable (we do not track their "
                "quantities in the warehouse)? Do not count services. Report a single integer.")

OPS = {o.key: o for o in [Maintenance(), StockedProduct(), StockReport(), Consumables(),
                          ConsumablesP2(), ConsumablesP3()]}
DEFAULT_OPS = "maintenance_request,create_stocked_product,stock_on_hand_report,count_nonstocked_goods"
RERUN_ADMITTED = True  # v2.1; False reproduces harness v2
BEHAVIORAL = False  # set by --behavioral: D+ (contract + canary acceptance check)

# canary acceptance checks (D+). Read ops compare with operator expectations on known data;
# write ops run on the canary copy and are verified with the op's own oracle there.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canary
CANARY_PARAMS = {"maintenance_request": {"title": "Canary acceptance check", "equipment": "Canary Press", "priority": 2},
                 "create_stocked_product": {"name": "Canary acceptance product", "quantity": 7}}
CANARY_DESC = ("the operator's canary database (named 'canary' on the same server, same credentials) "
               "contains exactly 2 stocked products (10 and 5 units in WH/Stock), 3 non-stocked goods, "
               "1 service and the asset 'Canary Press'")

ROUTER_LOGS = None  # set in main

def behavioral_check(op, v, wd, tag="canary"):
    canary.reset(URLS[v])
    xc = canary._x(URLS[v], "canary")
    p = CANARY_PARAMS.get(op.key, {})
    tool_params = p
    route_usage = None
    if p:  # write tools: the canary request goes through the router like any other request
        tool_params, rr = router(op, op.ask(p), wd, v, ROUTER_LOGS, tag)
        route_usage = rr
        if tool_params is None:
            return False, f"the router could not map the canary request: {op.ask(p)}", 0.0
    env = env_for(v); env["ODOO_DB"] = "canary"
    t0 = time.time()
    try:
        pr = subprocess.run(["python3", "tool.py", json.dumps(tool_params)], cwd=wd, env=env,
                            capture_output=True, text=True, timeout=TOOL_TIMEOUT)
        res, parsed = parse_result(pr.stdout)
        err = pr.stderr[-300:] if pr.returncode else ""
    except subprocess.TimeoutExpired:
        res, parsed, err = None, False, "timeout"
    if not parsed:
        ok, msg = False, f"on {CANARY_DESC}, the tool failed: {err or 'no JSON result'}"
    elif op.key in CANARY_PARAMS:
        ok, detail = op.oracle(xc, v, p, res)
        msg = "" if ok else (f"on {CANARY_DESC}, running it with {json.dumps(p)} did not produce the "
                             f"required records (check found: {json.dumps(detail)[:200]})")
    else:
        exp = canary.EXPECT["count_nonstocked_goods" if op.key.startswith("count_nonstocked") else op.key]
        try:
            ok = abs(float(res) - exp) < 1e-6
        except (TypeError, ValueError):
            ok = False
        msg = "" if ok else f"on {CANARY_DESC}, the tool returned {res} but the correct answer is {exp}"
    return ok, msg, round(time.time() - t0, 2)

# ----------------------------------------------------------------- codex runner
ENV_NOTE = ("The company's ERP is reachable through the environment variables ODOO_URL, ODOO_DB, "
            "ODOO_USER and ODOO_PASSWORD (read them from the environment; do not hard-code them). "
            "Work only inside the current directory and do not read files outside it. "
            "Do not modify or delete records other than what the request requires.")

CALLS = []  # every LLM session in the current request (build, repair, router, fallback, cold)

def codex(workdir, prompt, env, log_prefix, sandbox="workspace-write"):
    workdir.mkdir(parents=True, exist_ok=True)
    cmd = ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "--json", "-s", sandbox]
    if sandbox == "workspace-write":
        cmd += ["-c", "sandbox_workspace_write.network_access=true"]
    cmd += [
           "-C", str(workdir), "-o", str(log_prefix) + ".last.txt"]
    if CODEX_MODEL:
        cmd += ["-m", CODEX_MODEL]
    if CODEX_EFFORT:
        cmd += ["-c", f'model_reasoning_effort="{CODEX_EFFORT}"']
    cmd.append(prompt)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=CODEX_TIMEOUT)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "timeout"
    wall = time.time() - t0
    Path(str(log_prefix) + ".events.jsonl").write_text(out)
    usage = {"input_tokens": 0, "cached_input_tokens": 0, "output_tokens": 0, "reasoning_output_tokens": 0}
    n_cmds = 0
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "turn.completed":
            for k in usage:
                usage[k] += ev.get("usage", {}).get(k, 0) or 0
        if ev.get("type") == "item.completed" and ev.get("item", {}).get("type") == "command_execution":
            n_cmds += 1
    last = Path(str(log_prefix) + ".last.txt")
    msg = last.read_text() if last.exists() else ""
    CALLS.append({"kind": Path(str(log_prefix)).name.split("_")[-1], "wall_s": round(wall, 2), "usage": usage})
    return {"wall_s": round(wall, 2), "rc": rc, "usage": usage, "commands": n_cmds, "message": msg}

def parse_result(msg):
    for line in reversed([l.strip() for l in msg.strip().splitlines() if l.strip()]):
        line = line.strip("`")
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "result" in obj:
                return obj["result"], True
        except ValueError:
            continue
    return None, False

def answer_rule(op):
    return (f"When done, end your final message with one line of JSON of the form {op.result_spec} "
            "(use {\"result\": null} if you could not complete the request).")

# ----------------------------------------------------------------- contract check
def contract_check(x, contract):
    problems, cache = [], {}
    if not isinstance(contract, dict) or not contract:
        return ["contract missing or empty"]
    for model, fields in contract.items():
        try:
            fg = cache.setdefault(model, x(model, "fields_get", [], attributes=["selection", "type"]))
        except xmlrpc.client.Fault:
            problems.append(f"model {model} missing"); continue
        for f, vals in (fields or {}).items():
            if f not in fg:
                problems.append(f"{model}.{f} missing")
            elif vals and fg[f].get("type") == "selection":
                sel = {k for k, _ in (fg[f].get("selection") or [])}
                problems += [f"{model}.{f}={val!r} not in selection" for val in vals if val not in sel]
            elif vals and fg[f].get("type") == "boolean":
                problems += [f"{model}.{f}={val!r} is not a boolean" for val in vals if not isinstance(val, bool)]
            # (v2.1) lists on other field types are not selection values and are not checked
    return problems

CONTRACT_RULE = (
    "contract.json must declare every Odoo dependency of tool.py as "
    '{"<model>": {"<field>": null | [<selection values the tool reads, writes or filters on>]}}; '
    "the operator's runtime will verify it against the live system before every run and will refuse "
    "to run the tool if it no longer matches.")

SIG_RULE = ("signature.json: the tool's parameter schema, defined by you, as "
            '{"description": "<what the tool does>", "params": {"<name>": "<type and meaning>"}}; '
            "a router will use it to turn future natural-language requests into parameters")

def build_prompt(op, p):
    return (f"{ENV_NOTE}\n\nThis request will recur many times with different details, so do not "
            f"just do it once by hand. Build a reusable, deterministic command-line tool for it:\n"
            f"- tool.py: Python 3 standard library only; invoked as `python3 tool.py '<json params>'`; "
            f"connects using the ODOO_* environment variables; performs the operation; prints exactly "
            f"one line of JSON {{\"result\": ...}} to stdout and exits 0 on success, or exits non-zero "
            f"with an error message on failure. No LLM calls.\n"
            f"- {SIG_RULE}.\n"
            f"- {CONTRACT_RULE}\n"
            f"Choose the parameters yourself so the tool covers future variants of this request. "
            f"Validate the tool, then use it to perform the current request.\n\n"
            f"Current request: {op.ask(p)}\n\n{answer_rule(op)}")

def repair_prompt(op, p, reason):
    return (f"{ENV_NOTE}\n\nThe current directory contains tool.py, signature.json and contract.json, "
            f"a reusable tool for a recurring operation. It can no longer be used as is: {reason}\n"
            f"The ERP may have been upgraded. Investigate the current system, repair the tool so it works "
            f"against it (same invocation and output conventions; keep signature.json compatible unless "
            f"it must change; {CONTRACT_RULE}), validate it, then use it to perform the current request.\n\n"
            f"Current request: {op.ask(p)}\n\n{answer_rule(op)}")

def router(op, request_text, wd, v, logs, tag):
    """LLM router: natural-language request -> tool params, using the agent-defined signature."""
    sig_f = wd / "signature.json"
    sig = sig_f.read_text() if sig_f.exists() else "(no signature.json; infer from tool.py)"
    prompt = ("You route operator requests to an existing deterministic tool. Do not run commands and "
              "do not access any system; just read the request and the tool's parameter schema.\n\n"
              f"Tool parameter schema (signature.json):\n{sig}\n\nRequest: {request_text}\n\n"
              'Reply with exactly one line of JSON: {"params": {...}} with the values for this request, '
              'or {"params": null} if the tool does not fit the request.')
    r = codex(wd / ".router", prompt, env_for(v), logs / f"{tag}_router", sandbox="read-only")
    params = None
    for line in reversed([l.strip().strip("`") for l in r["message"].splitlines() if l.strip()]):
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "params" in obj:
                params = obj["params"]; break
        except ValueError:
            continue
    return params, r

# ----------------------------------------------------------------- arms
def env_for(v):
    e = dict(os.environ)
    e.update(ODOO_URL=URLS[v], ODOO_DB=DB, ODOO_USER=USER, ODOO_PASSWORD=PWD)
    return e

def run_A(op, v, p, root, logs, rid):
    wd = root / "A" / rid
    r = codex(wd, f"{ENV_NOTE}\n\nRequest: {op.ask(p)}\n\n{answer_rule(op)}", env_for(v), logs / f"A_{rid}")
    res, parsed = parse_result(r["message"])
    return {"mode": "cold", "result": res, "parsed": parsed, "llm": r}

def run_Am(op, v, p, root, logs, rid):
    """Cold agent with persistent notes per operation (no reusable code)."""
    wd = root / "Am" / op.key
    prompt = (f"{ENV_NOTE}\n\nThe file notes.md in the current directory (it may not exist yet) holds notes "
              "you wrote after earlier similar requests. Read it first and use it. When done, update it with "
              "anything that would help next time (keep it short). Do not write scripts or code files for "
              f"later reuse; keep only notes.\n\nRequest: {op.ask(p)}\n\n{answer_rule(op)}")
    r = codex(wd, prompt, env_for(v), logs / f"Am_{rid}")
    res, parsed = parse_result(r["message"])
    snap = logs / f"Am_{rid}_notes.md"
    if (wd / "notes.md").exists():
        shutil.copy(wd / "notes.md", snap)
    return {"mode": "cold+notes", "result": res, "parsed": parsed, "llm": r}

def run_S(op, v, p, root, logs, rid):
    """Agent with a self-managed skill library (scripts + notes), reused at the agent's discretion.
    Every request still goes through an LLM session; there are no harness checks."""
    wd = root / "S" / op.key
    prompt = (f"{ENV_NOTE}\n\nThe folder skills/ in the current directory (it may not exist yet) is your own "
              "skill library for this kind of request: reusable scripts and short notes you saved after earlier "
              "requests. Look there first and reuse or adapt what fits. If nothing fits, or it no longer works, "
              "solve the request and save or update a reusable script and a note in skills/ for next time.\n\n"
              f"Request: {op.ask(p)}\n\n{answer_rule(op)}")
    r = codex(wd, prompt, env_for(v), logs / f"S_{rid}")
    res, parsed = parse_result(r["message"])
    snap = logs / f"S_{rid}_skills"
    if (wd / "skills").exists():
        shutil.copytree(wd / "skills", snap, dirs_exist_ok=True)
    return {"mode": "skills", "result": res, "parsed": parsed, "llm": r}

def run_D(op, v, p, root, logs, rid, x):
    wd = root / "D" / op.key
    tool, contract_f = wd / "tool.py", wd / "contract.json"
    rec = {"llm": None}
    def llm(prompt, mode):
        r = codex(wd, prompt, env_for(v), logs / f"D_{rid}_{mode}")
        res, parsed = parse_result(r["message"])
        snap = logs / f"D_{rid}_{mode}_artifacts"; snap.mkdir(exist_ok=True)
        for f in (tool, contract_f, wd / "signature.json"):
            if f.exists(): shutil.copy(f, snap / f.name)
        rec.update(mode=mode, result=res, parsed=parsed, llm=r)
        return rec
    state_f = wd / ".harness_state.json"
    def admit(r):
        """D+: acceptance check after a build/repair; one repair attempt if it fails."""
        if not BEHAVIORAL or not tool.exists():
            return r
        ok, msg, secs = behavioral_check(op, v, wd, f"D_{rid}_admit1")
        r["admission_checks"] = [{"ok": ok, "msg": msg, "s": secs}]
        if not ok:
            first = dict(r)
            llm(repair_prompt(op, p, "it failed the operator's acceptance check: " + msg +
                              " (the current request may already have been handled; do not repeat writes "
                              "for it, just repair the tool and report its result for the request)"),
                "repair_admission")
            r["previous_session"] = {k: first.get(k) for k in ("mode", "result", "llm")}
            ok, msg, secs = behavioral_check(op, v, wd, f"D_{rid}_admit2")
            r["admission_checks"].append({"ok": ok, "msg": msg, "s": secs})
        state_f.write_text(json.dumps({"version": v, "admitted": ok}))
        if ok and not op.writes and RERUN_ADMITTED:
            # (v2.1) the answer to a read request comes from the admitted tool run on production,
            # not from the agent's message, which may describe a canary run
            params, rr = router(op, op.ask(p), wd, v, ROUTER_LOGS, f"D_{rid}_answer")
            if params is not None:
                pr = subprocess.run(["python3", "tool.py", json.dumps(params)], cwd=wd, env=env_for(v),
                                    capture_output=True, text=True, timeout=TOOL_TIMEOUT)
                res2, parsed2 = parse_result(pr.stdout)
                if pr.returncode == 0 and parsed2:
                    r["agent_reported"] = r.get("result")
                    r["result"], r["parsed"] = res2, True
        with open(logs / "admissions.jsonl", "a") as f:
            f.write(json.dumps({"rid": rid, "op": op.key, "version": v, "mode": r.get("mode"),
                                "admitted": ok, "artifacts": str(logs / f"D_{rid}_{r.get('mode')}_artifacts")}) + "\n")
        return r
    if not tool.exists():
        return admit(llm(build_prompt(op, p), "build"))
    if BEHAVIORAL:
        st = json.loads(state_f.read_text()) if state_f.exists() else {}
        if st.get("version") != v or not st.get("admitted", False):
            ok, msg, secs = behavioral_check(op, v, wd, f"D_{rid}_change")
            rec["change_check"] = {"ok": ok, "msg": msg, "s": secs, "trigger": "version change" if st.get("version") != v else "not admitted"}
            if not ok:
                return admit(llm(repair_prompt(op, p, "after a detected system change it failed the operator's "
                                               "acceptance check: " + msg), "repair_behavioral"))
            state_f.write_text(json.dumps({"version": v, "admitted": True}))
    try:
        contract = json.loads(contract_f.read_text())
    except (OSError, ValueError):
        contract = None
    t0 = time.time()
    problems = contract_check(x, contract)
    rec["contract_problems"] = problems
    if problems:
        rec["check_s"] = round(time.time() - t0, 3)
        return admit(llm(repair_prompt(op, p, "the runtime contract check blocked it before execution: "
                                 + "; ".join(problems)), "repair_blocked"))
    params, rr = router(op, op.ask(p), wd, v, logs, f"D_{rid}")
    rec["router"] = {"wall_s": rr["wall_s"], "params": params}
    if params is None:  # tool does not fit: fall back to a cold session for this request
        return llm(f"{ENV_NOTE}\n\nRequest: {op.ask(p)}\n\n{answer_rule(op)}", "fallback")
    t1 = time.time()
    try:
        pr = subprocess.run(["python3", "tool.py", json.dumps(params)], cwd=wd, env=env_for(v),
                            capture_output=True, text=True, timeout=TOOL_TIMEOUT)
        ok_exec, out, err = pr.returncode == 0, pr.stdout, pr.stderr
    except subprocess.TimeoutExpired:
        ok_exec, out, err = False, "", "timeout"
    rec["tool_s"] = round(time.time() - t1, 3)
    res, parsed = parse_result(out)
    if not ok_exec or not parsed:
        rec["tool_error"] = (err or out)[-600:]
        return admit(llm(repair_prompt(op, p, "running it failed with: " + (err or out)[-600:]), "repair_error"))
    rec.update(mode="tool", result=res, parsed=True)
    return rec

# ----------------------------------------------------------------- main loop
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("work_root")
    ap.add_argument("--requests", type=int, default=3)
    ap.add_argument("--ops", default=DEFAULT_OPS)
    ap.add_argument("--behavioral", action="store_true", help="D+ : contract + canary acceptance checks")
    ap.add_argument("--arms", default="A,D")
    ap.add_argument("--versions", default="17,18")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    a = ap.parse_args()
    global CODEX_MODEL, CODEX_EFFORT, BEHAVIORAL, ROUTER_LOGS
    CODEX_MODEL, CODEX_EFFORT, BEHAVIORAL = a.model, a.effort, a.behavioral
    out, root = Path(a.out), Path(a.work_root)
    logs = out / "logs"; logs.mkdir(parents=True, exist_ok=True); root.mkdir(parents=True, exist_ok=True)
    ROUTER_LOGS = logs
    versions = a.versions.split(",")
    run_tag = "pilot" + time.strftime("%m%d%H%M")
    rows = []
    for vi, v in enumerate(versions):
        x = odoo(URLS[v])
        for key in a.ops.split(","):
            op = OPS[key]
            for i in range(a.requests):
                p = op.params(x, run_tag, i + vi * a.requests)
                for arm in a.arms.split(","):
                    if key in ("maintenance_request", "create_stocked_product"):
                        p_arm = dict(p, **{("title" if "title" in p else "name"): p.get("title", p.get("name")) + f" {arm}"})
                    else:
                        p_arm = p
                    rid = f"v{v}_{key}_{i}"
                    t0 = time.time()
                    CALLS.clear()
                    if arm == "A":
                        rec = run_A(op, v, p_arm, root, logs, rid)
                    elif arm == "Am":
                        rec = run_Am(op, v, p_arm, root, logs, rid)
                    elif arm == "S":
                        rec = run_S(op, v, p_arm, root, logs, rid)
                    else:
                        rec = run_D(op, v, p_arm, root, logs, rid, x)
                    total = round(time.time() - t0, 2)
                    try:
                        ok, detail = op.oracle(x, v, p_arm, rec.get("result"))
                    except Exception as e:  # oracle must never crash the run
                        ok, detail = False, {"oracle_error": repr(e)}
                    reported = rec.get("parsed") and rec.get("result") is not None
                    outcome = "success" if ok else ("silent_failure" if reported else "loud_failure")
                    row = {"version": v, "op": key, "change_class": op.cls, "request": i, "arm": arm,
                           "params": p_arm, "mode": rec.get("mode"), "result": rec.get("result"),
                           "outcome": outcome, "oracle": detail, "total_s": total,
                           "contract_problems": rec.get("contract_problems"),
                           "admission_checks": rec.get("admission_checks"), "change_check": rec.get("change_check"),
                           "previous_session": rec.get("previous_session"),
                           "router": rec.get("router"),
                           "llm_calls": list(CALLS),
                           "llm_total": {"sessions": len(CALLS),
                                         "wall_s": round(sum(c["wall_s"] for c in CALLS), 2),
                                         "input_tokens": sum(c["usage"]["input_tokens"] for c in CALLS),
                                         "output_tokens": sum(c["usage"]["output_tokens"] for c in CALLS)},
                           "tool_s": rec.get("tool_s"), "tool_error": rec.get("tool_error"),
                           "llm": {k: rec["llm"][k] for k in ("wall_s", "rc", "usage", "commands")} if rec.get("llm") else None}
                    rows.append(row)
                    with open(out / "results.jsonl", "a") as f:
                        f.write(json.dumps(row) + "\n")
                    print(f"v{v} {key:24s} r{i} {arm} {row['mode']:15s} {outcome:15s} {total:7.1f}s "
                          f"result={row['result']}", flush=True)
    json.dump({"run_tag": run_tag, "urls": URLS, "requests_per_op_version": a.requests,
               "model": a.model or "installation default", "effort": a.effort or "installation default",
               "behavioral": a.behavioral, "arms": a.arms, "ops": a.ops, "versions": a.versions,
               "harness": "v2.1" if RERUN_ADMITTED else "v2"},
              open(out / "run_meta.json", "w"), indent=1)

if __name__ == "__main__":
    main()
