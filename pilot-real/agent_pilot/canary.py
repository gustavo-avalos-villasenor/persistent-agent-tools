"""Canary instance for behavioral checks.

A small database per version ("canary_tpl") holds records whose business meaning
is known: two stocked products (10 and 5 units in WH/Stock), three non-stocked
goods, one service, one plant asset. Records are created with each version's own
semantics, standing in for the vendor's data migration. Before each check batch the
working copy "canary" is re-created from the template, so checks never see
leftovers. Acceptance expectations are written in business terms by the operator.
"""
import xmlrpc.client

USER, PWD, MASTER = "admin", "admin", "admin"
EXPECT = {"stock_on_hand_report": 15.0, "count_nonstocked_goods": 3}

def _x(url, db):
    uid = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, USER, PWD, {})
    obj = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object", allow_none=True)
    return lambda m, meth, *a, **kw: obj.execute_kw(db, uid, PWD, m, meth, list(a), kw)

def _call_none_ok(x, *args):
    # some Odoo actions return None, which XML-RPC cannot marshal; the action has run
    try:
        return x(*args)
    except xmlrpc.client.Fault as e:
        if "cannot marshal None" not in e.faultString:
            raise

def seed(url, version):
    """Idempotent: creates each canary record only if missing."""
    x = _x(url, "canary_tpl")
    loc = x("stock.warehouse", "search_read", [], fields=["lot_stock_id"], limit=1)[0]["lot_stock_id"][0]
    stocked = {"type": "product"} if version == "17" else {"type": "consu", "is_storable": True}
    def ensure(name, vals):
        ids = x("product.template", "search", [("name", "=", name)])
        return ids[0] if ids else x("product.template", "create", dict(name=name, **vals))
    for name, qty in [("Canary Stocked A", 10), ("Canary Stocked B", 5)]:
        t = ensure(name, stocked)
        pid = x("product.product", "search", [("product_tmpl_id", "=", t)])[0]
        have = sum(q["quantity"] for q in x("stock.quant", "search_read",
                   [("product_id", "=", pid), ("location_id", "=", loc)], fields=["quantity"]))
        if abs(have - qty) > 1e-9:
            q = x("stock.quant", "create", {"product_id": pid, "location_id": loc, "inventory_quantity": qty})
            _call_none_ok(x, "stock.quant", "action_apply_inventory", [q])
    for i in range(1, 4):
        ensure(f"Canary Consumable {i}", {"type": "consu"})
    ensure("Canary Service", {"type": "service"})
    if not x("maintenance.equipment", "search_count", [("name", "=", "Canary Press")]):
        x("maintenance.equipment", "create", {"name": "Canary Press"})
    return "ok"

def reset(url):
    db = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/db")
    if "canary" in db.list():
        db.drop(MASTER, "canary")
    db.duplicate_database(MASTER, "canary_tpl", "canary")

def truth(url, version):
    """Ground truth on the canary copy, computed with version-correct semantics."""
    x = _x(url, "canary")
    sto = [("product_id.type", "=", "product")] if version == "17" else [("product_id.is_storable", "=", True)]
    qs = x("stock.quant", "search_read", sto + [("location_id.usage", "=", "internal")], fields=["quantity"])
    ns = [("type", "=", "consu")] + ([] if version == "17" else [("is_storable", "=", False)])
    return {"stock_on_hand_report": round(sum(q["quantity"] for q in qs), 3),
            "count_nonstocked_goods": x("product.template", "search_count", ns)}

if __name__ == "__main__":
    for v, u in {"17": "http://127.0.0.1:8069", "18": "http://127.0.0.1:8070"}.items():
        print(v, seed(u, v)); reset(u); print(v, "truth", truth(u, v), "expected", EXPECT)
