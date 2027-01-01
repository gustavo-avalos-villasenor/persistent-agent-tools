# Second application: ERPNext v14 -> v15 -> v16 (blind lifecycle study)

Stacks: `docker-compose.yml` (one project per version: erp14/erp15/erp16, backend on
127.0.0.1:8114/8115/8116; v16 uses MariaDB 11.8, others 10.6). `setup_site.sh N` creates site
erp.localhost; `complete_setup.py URL [SITE]` runs the setup wizard (synthetic company "Plant Co").
Canary: site canary.localhost per stack, `canary_erp.py` (seed, mysqldump/restore reset, business
expectations). Tools: `tools/<op>/vNN/tool.py` (stdlib REST client `tools/common.py`).
Runner: `run_erp.py VERSION [--pre]`; reference oracles recompute stock from Stock Ledger Entry.

Blind protocol: v14 tools+canary frozen (`freeze/v14.txt`) before v15 was installed; v15 tool set
frozen (`freeze/v15.txt`) before v16 was installed.

Result (`erpnext_summary.json`): 18 encounters; 1 break (v15: Supplier cannot use a group
supplier group -> validation error, C3, loud), repaired with 3 lines; v16 broke nothing.
Canary vs production: TP 1, TN 17, FP 0, FN 0.
Images: frappe/erpnext:v14.92.12, v15.126.0, v16.60.0; mariadb:10.6 / 11.8; redis:6.2-alpine.

Migrated canary (2026-11-25): `canary_migrate.sh` restores the v14-seeded canary dump on a new site
`canarymig.localhost` of the v15 stack and runs `bench migrate`, then carries the result to v16 the
same way (`canary_mig_v15.sql`, `canary_mig_v16.sql`, logs `canary_mig_*.log`).
`compare_migrated_canary.py` runs the pre- and post-repair tool sets of v15 and v16 on it:
36/36 verdicts equal to the re-seeded canary and to production (`results/migrated_canary.json`).
