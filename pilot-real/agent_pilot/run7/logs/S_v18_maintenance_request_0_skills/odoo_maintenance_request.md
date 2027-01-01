# Odoo maintenance request helper

`odoo_maintenance_request.py` uses Odoo JSON-RPC and reads `ODOO_URL`,
`ODOO_DB`, `ODOO_USER`, and `ODOO_PASSWORD` from the environment. Invoke it
with `--equipment`, `--title`, and `--priority` (`0`-`3`). It requires an exact
single equipment match, creates a corrective `maintenance.request`, then reads
it back to verify the values.
