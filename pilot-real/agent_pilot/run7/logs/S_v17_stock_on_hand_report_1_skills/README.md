# Odoo stock queries

`odoo_total_internal_stock.py` reads `ODOO_URL`, `ODOO_DB`, `ODOO_USER`, and
`ODOO_PASSWORD` from the environment and sums `stock.quant.quantity` for
storable products in locations whose usage is `internal`. It performs no writes.
