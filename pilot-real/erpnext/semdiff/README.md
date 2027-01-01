# Differential search for silent changes in real ERPNext upgrades (2026-11-25)

No prior inspection of release notes: the method is mechanical.

1. `prod_v14_base.sql`: dump of the v14 production site; restored as `diffsrc.localhost` on v14
   (`migrate_site.sh 14 ...`). `scenario.py 14 diffsrc.localhost t14b` adds a business scenario
   (batch item received 20 and issued 5, serial item received 3, purchase receipt 10 @ 50, delivery note
   4 @ 80). (`t14` was a first run whose customer step failed; its data remain on the site.)
2. `src_v14.sql` → `migrate_site.sh 15 ... diffmig.localhost mig_v15.sql` → `migrate_site.sh 16 ...
   mig_v16.sql`: the vendor's `bench migrate` on each version (`chain.log`, `log_*`).
3. `rowdiff.py --load`: migration differential on the three dumps (scratch DBs `semdiff_v14/15/16` on the
   erp16 MariaDB). Result: 0 stored values changed in existing business records; columns added in 18
   (14→15) and 19 (15→16) tables (`rowdiff.json`).
4. `scenario.py` re-run on the migrated v15 and v16 sites (tags t15, t16); `writediff.py` compares which
   columns each operation populates. 14→15: Stock Ledger Entry `batch_no` (2 steps) and `serial_no` no
   longer written; delivery-note SLE `incoming_rate` 50 → 0. 15→16: item `description` not copied to rows;
   purchase receipt tax-withholding net totals 500 → 0 (`writediff.json`).
5. `batch_tool/`: a batch-stock tool in the style of v14's ledger report (sum of SLE by `batch_no`), frozen
   (`FREEZE.txt`) **after** the change was found. `evaluate.py`: contract check pass on v14/15/16;
   read-only canary on a pre-upgrade batch pass on all; write-then-read canary (new batch, 7 units) flags
   on v15 and v16 (tool 0); production: pre-upgrade batches correct, new batches 0 instead of 15 on v15
   and v16 (`evaluation.json`).
6. `agents/`: cold agent with and without the introspection sentence on v15 (batch Bt15-0001, truth 15),
   gpt-5.6-luna low: 4/4 and 4/4 correct; the cold agents called the vendor's `get_batch_qty`.

Sites left on the stacks: `diffsrc.localhost` (v14), `diffmig.localhost` (v15, v16); scratch DBs
`semdiff_v14/15/16` on erp16-db.

## Extended scenario (scenario2.py: manufacturing, stock reconciliation, sales and purchase cycles, payments, journal)
22/22 steps succeed on v14, v15, v16. `src2_v14.sql` → `mig2_v15.sql` → `mig2_v16.sql` (site diffmig2.localhost).
Migration differential (`rowdiff.py --load --set2`, `rowdiff2.json`): 14→15 rewrote only Sales/Purchase Order
`title` (template `{customer_name}` rendered); 15→16 none. Write-path differential (`writediff2.py`,
`writediff2.json`): 6 column differences on 14→15 (e.g. outgoing SLE and Sales Invoice Item `incoming_rate` no
longer stored; payment-entry account balances) and 32 on 15→16 (item descriptions not copied to rows, payment-entry
balances no longer computed, tax-withholding net totals 0, `use_serial_batch_fields` default 0→1). These are
candidates; only the batch change was traced to a tool failure.

Cleanup 2026-11-25: sites diffsrc/diffmig/diffmig2/canarymig and scratch DBs semdiff*/semdiff2* removed. Final site
states kept in `final_dumps/` (hashes in `final_dumps/SHA256SUMS.txt`); inputs and migrated dumps (`*_v1?.sql`) kept.
The traceless Odoo DBs (sem_prod, sem_canary_tpl) were removed too; `traceless_semantic/setup_env.py create` rebuilds them.
