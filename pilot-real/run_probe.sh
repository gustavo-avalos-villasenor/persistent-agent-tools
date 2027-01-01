#!/usr/bin/env bash
# Reproduce the Odoo 17 -> 18 stale-tool probe from scratch.
set -euo pipefail
cd "$(dirname "$0")"
docker compose -p adaptpilot up -d db17 db18
for v in 17 18; do
  docker compose -p adaptpilot run --rm odoo$v odoo -d pilot -i base,maintenance,stock,mrp \
    --stop-after-init --db_host=db$v --db_user=odoo --db_password=odoo > init$v.log 2>&1 &
done; wait
docker compose -p adaptpilot up -d odoo17 odoo18
until curl -sf -o /dev/null http://127.0.0.1:8069/web/login && curl -sf -o /dev/null http://127.0.0.1:8070/web/login; do sleep 2; done
python3 -I tools/schema_diff.py http://127.0.0.1:8069 http://127.0.0.1:8070 schema_diff_17_18.json
python3 -I tools/stale_tool_probe.py stale_tool_probe_17_18.json
python3 -I tools/contract_check.py contract_check_17_18.json
python3 -I tools/semantic_probe.py semantic_probe_17_18.json
