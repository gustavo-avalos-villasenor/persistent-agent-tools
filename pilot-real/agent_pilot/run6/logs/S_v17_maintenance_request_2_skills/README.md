# Odoo maintenance request skill

Use `odoo_maintenance_request.py` with the Odoo credentials supplied in
`ODOO_URL`, `ODOO_DB`, `ODOO_USER`, and `ODOO_PASSWORD`. It resolves the exact
equipment name and creates one corrective `maintenance.request` with priority
the configured priority; it refuses to create anything if the equipment match
is not unique. Update the request constants in the script before reuse. Odoo's
priority values are strings on the 0-3 scale (for example, `"2"` means two
stars).
