# Odoo stocked product procedure

`odoo_stock_product.py` reads `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, and
`ODOO_PASSWORD`, creates (or safely reuses) a storable `product.template`,
sets an inventory adjustment in `WH/Stock` (the quantity is the optional
second command-line argument, defaulting to 10), applies it with
`stock.quant.action_apply_inventory`, and verifies `qty_available`.

The Odoo 17 XML-RPC endpoint can report an XML-RPC `None` marshalling fault
after the inventory action even though the transaction succeeds, so the
script tolerates that specific fault and verifies the resulting quantity.
