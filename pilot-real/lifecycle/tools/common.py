import json, os, sys, xmlrpc.client
def conn():
    url, db = os.environ["ODOO_URL"], os.environ["ODOO_DB"]
    u, pw = os.environ["ODOO_USER"], os.environ["ODOO_PASSWORD"]
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, u, pw, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: obj.execute_kw(db, uid, pw, m, meth, list(a), kw)
def call_none_ok(x, *a):
    try:
        return x(*a)
    except xmlrpc.client.Fault as e:
        if "cannot marshal None" not in e.faultString:
            raise
def main(fn):
    try:
        p = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
        print(json.dumps({"result": fn(conn(), p)}))
    except Exception as e:
        print(str(e).strip().splitlines()[-1][:300], file=sys.stderr); sys.exit(1)
