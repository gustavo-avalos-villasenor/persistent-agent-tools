Odoo JSON-RPC: authenticate via /jsonrpc using ODOO_* env vars. In this instance, a stocked product template uses type="consu" plus is_storable=true (not type="product"). Set WH/Stock inventory with stock.quant inventory_quantity, then action_apply_inventory; verify quantity and qty_available.

For stock.quant create, pass a single vals dict as the execute_kw positional arg (`[{...}]`); action_apply_inventory takes a list of scalar quant IDs. Product created here: template 73, variant 82, WH/Stock quant 114, quantity 10.
Latest request: template 5, variant 5, WH/Stock quant 9, quantity 15; action_apply_inventory args must be `[quant_id]` (not `[[quant_id]]`).

Latest request: template 8, variant 8, WH/Stock quant 15, quantity 20; verified qty_available=20.
