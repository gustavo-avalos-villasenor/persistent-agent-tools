# Odoo stocked product helper

`create_stocked_product.py` creates (or safely reuses) a named Odoo product with
`type=product`, then applies its inventory quantity at the internal location
whose complete name is `WH/Stock`. It reads all connection settings from the
`ODOO_URL`, `ODOO_DB`, `ODOO_USER`, and `ODOO_PASSWORD` environment variables.

Optional environment overrides are `PRODUCT_NAME` and `TARGET_QTY`.
