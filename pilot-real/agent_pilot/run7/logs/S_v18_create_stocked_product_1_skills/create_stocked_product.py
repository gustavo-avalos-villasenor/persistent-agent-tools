"""Create an Odoo storable product and set inventory at WH/Stock.

Uses ODOO_URL, ODOO_DB, ODOO_USER, and ODOO_PASSWORD from the environment.
"""
import os
import xmlrpc.client

NAME = os.environ.get("PRODUCT_NAME", "pilot11241215 spare part 0 S")
TARGET_QTY = float(os.environ.get("TARGET_QTY", "5"))

db = os.environ["ODOO_DB"]
password = os.environ["ODOO_PASSWORD"]
base = os.environ["ODOO_URL"].rstrip("/")
uid = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/common").authenticate(
    db, os.environ["ODOO_USER"], password, {}
)
models = xmlrpc.client.ServerProxy(base + "/xmlrpc/2/object")


def call(model, method, args=None, kwargs=None):
    return models.execute_kw(db, uid, password, model, method, args or [], kwargs or {})


location = call("stock.location", "search", [[("complete_name", "=", "WH/Stock")]], {"limit": 1})[0]
templates = call("product.template", "search", [[("name", "=", NAME)]], {"limit": 1})
if templates:
    template_id = templates[0]
    template = call("product.template", "read", [[template_id]], {"fields": ["type", "is_storable", "product_variant_id"]})[0]
    if template.get("is_storable") is not True:
        raise RuntimeError("Existing product is not storable")
else:
    # Newer Odoo versions represent stocked goods as type=consu plus
    # is_storable=True; older versions may still accept type=product.
    try:
        template_id = call("product.template", "create", [{"name": NAME, "type": "consu", "is_storable": True}])
    except xmlrpc.client.Fault as error:
        if "Wrong value for product.template.type" not in str(error):
            raise
        template_id = call("product.template", "create", [{"name": NAME, "type": "product"}])
    template = call("product.template", "read", [[template_id]], {"fields": ["product_variant_id"]})[0]

variant_id = template["product_variant_id"][0]
quants = call("stock.quant", "search", [[("product_id", "=", variant_id), ("location_id", "=", location)]], {"limit": 1})
quant_id = quants[0] if quants else call("stock.quant", "create", [{"product_id": variant_id, "location_id": location}])
call("stock.quant", "write", [[quant_id], {"inventory_quantity": TARGET_QTY, "inventory_quantity_set": True}])
try:
    call("stock.quant", "action_apply_inventory", [[quant_id]])
except xmlrpc.client.Fault as error:
    # Some Odoo XML-RPC endpoints execute this void method but fail to marshal None.
    if "cannot marshal None" not in str(error):
        raise

print({"template_id": template_id, "variant_id": variant_id, "quantity": call(
    "stock.quant", "read", [[quant_id]], {"fields": ["quantity"]}
)[0]["quantity"]})
