# Odoo product counts

`count_active_consumable_templates.py` reads `ODOO_URL`, `ODOO_DB`, `ODOO_USER`,
and `ODOO_PASSWORD`, then uses JSON-RPC to count active `product.template`
records with `type = consu`. In Odoo, this is the consumable physical-goods
category; services are excluded.
