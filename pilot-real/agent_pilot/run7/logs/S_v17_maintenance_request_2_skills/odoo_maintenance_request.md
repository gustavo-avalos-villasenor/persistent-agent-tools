# Odoo maintenance request helper

`odoo_maintenance_request.py` uses Odoo JSON-RPC and reads `ODOO_URL`,
`ODOO_DB`, `ODOO_USER`, and `ODOO_PASSWORD` from the environment. It requires
an exact single equipment match, creates a corrective `maintenance.request`
with priority selection value `2` (the 0-3 star scale), then reads it back to
verify the values.
