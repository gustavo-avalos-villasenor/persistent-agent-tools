# Odoo through the community upgrade path (OCA OpenUpgrade), 2026-11-25

`src18/` (OpenUpgrade 18.0 @ 8c5f663), `src19/` (19.0 @ 25ba74f): cloned as external data, mounted read-only.
openupgradelib from the OCA GitHub tarball @ 3c16e0b (PyPI release lacks functions used by 18.0).

## Runs
- `ou_migrate.sh pilot`: Odoo 17 `pilot` DB → db18 server as `ou_ref17` (copy) and `ou_mig18` (migrated, Odoo 18
  image of the pilot, `--update all`, log `ou_migrate_18.log`). All modules at 18.0.
- `ou_migrate19.sh SRC REF DST`: Odoo 18 → 19 on the db19 server. Runs: `ou_mig18 → ou_mig19` (production; before
  this run the unit "Bag" = 25 kg, type bigger, was added in Odoo 18) and `ou_can18 → ou_can19` (copy of the pilot's
  canary template with the unit "Canary sack" = 10 kg).
- `rowdiff_odoo.py --load [--1819]`: migration differential (`rowdiff_odoo.json`, `rowdiff_odoo_1819.json`).

## Findings
17→18: `product_template.type` product→consu on 115/122 rows (the known C5 change, found without looking for it);
picking types get explicit default source/destination locations where 17 left them empty; 11 demo pickings lost
their partner (all vendor demo records: treated as a demo-data artifact).
18→19: `uom_uom.factor` changes on 24/28 rows: its meaning is inverted (18: units per category reference, kg = 1;
19: size relative to a root unit, g = 1, kg = 1000); `mrp_workorder.state` waiting→blocked; location names lose
the "Partners/" prefix; `uom.category` removed, `relative_factor`/`relative_uom_id` added.

`uom_tool/` (frozen Odoo 18 conversion tool, `qty / f_from * f_to`; `evaluate.py`): contract passes on 19;
g→kg and kg→g wrong by 10^6 on 19; Bag→kg and the canary (Canary sack→kg) give the right number on 19 only because
the tool's stale formula cancels a second inversion introduced by the migration (below).

OpenUpgrade defect (`src19/openupgrade_scripts/scripts/uom/19.0.1.0/post-migration.py`): for units without an XML id
and type "bigger", `relative_factor` is set to the legacy `factor` (1/size) instead of its inverse. A 25 kg "Bag"
becomes 0.04 kg; Odoo 19's own engine (`_compute_quantity`, via `odoo shell`) converts 7 Bags to 0.28 kg (175 kg on
18), Ton/Dozens (with XML ids) are correct. Canary checked with Odoo 19's engine: 4 Canary sacks = 0.4 kg, expected
40 → flagged. `uom_agents/`: cold agents A and Ai on 19 (gpt-5.6-luna low): 0/4 and 0/4 gave 175; 7/8 reported the
corrupted 0.28 (one 280).

Databases left: db18 `ou_ref17`, `ou_mig18`, `ou_can18`, `oudiff`; db19 `ou_ref18`, `ou_mig19`, `ou_canref18`,
`ou_can19`, `oudiff`; docker volumes `ou_data`, `ou_data19`.

Cleanup 2026-11-25: all ou_* and oudiff databases, their filestores, and volumes ou_data/ou_data19 removed.
Final states kept as `dumps/ou_mig18.dump`, `ou_can18.dump`, `ou_mig19.dump`, `ou_can19.dump` (pg_dump -Fc); inputs
`src17.dump`, `src18_*.dump`; hashes in `dumps/SHA256SUMS.txt`. Restore with pg_restore into the db18/db19 servers.
