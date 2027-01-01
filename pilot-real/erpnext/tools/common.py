"""Minimal Frappe/ERPNext REST client (stdlib only) for the deterministic tools."""
import http.cookiejar, json, os, sys, urllib.parse, urllib.request

class Frappe:
    def __init__(self):
        self.base = os.environ["ERP_URL"].rstrip("/")
        self.host = os.environ.get("ERP_SITE", "erp.localhost")
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.call("POST", "/api/method/login", {"usr": os.environ["ERP_USER"], "pwd": os.environ["ERP_PASSWORD"]})
    def call(self, method, path, data=None, params=None):
        url = self.base + path + ("?" + urllib.parse.urlencode(params) if params else "")
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(url, data=body, method=method,
                                     headers={"Host": self.host, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with self.op.open(req, timeout=120) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            try:
                j = json.loads(msg); msg = j.get("exception") or j.get("_server_messages") or j.get("message") or msg
            except ValueError:
                pass
            raise RuntimeError(f"HTTP {e.code}: {str(msg)[-300:]}")
    def get_list(self, doctype, fields=("name",), filters=None, limit=0):
        p = {"fields": json.dumps(list(fields)), "limit_page_length": limit or 0}
        if filters is not None:
            p["filters"] = json.dumps(filters)
        return self.call("GET", f"/api/resource/{urllib.parse.quote(doctype)}", params=p)["data"]
    def get_doc(self, doctype, name):
        return self.call("GET", f"/api/resource/{urllib.parse.quote(doctype)}/{urllib.parse.quote(name)}")["data"]
    def insert(self, doctype, doc):
        return self.call("POST", f"/api/resource/{urllib.parse.quote(doctype)}", doc)["data"]
    def submit(self, doctype, name):
        return self.call("PUT", f"/api/resource/{urllib.parse.quote(doctype)}/{urllib.parse.quote(name)}", {"docstatus": 1})["data"]

def main(fn):
    try:
        p = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
        print(json.dumps({"result": fn(Frappe(), p)}))
    except Exception as e:
        print(str(e).strip().splitlines()[-1][:300] if str(e).strip() else repr(e), file=sys.stderr); sys.exit(1)
