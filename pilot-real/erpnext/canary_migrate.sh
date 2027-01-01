#!/usr/bin/env bash
# Migrate the ERPNext canary through the vendor's own upgrade path instead of re-seeding it.
#   canary_migrate.sh 15 canary_v14.sql   -> site canarymig.localhost on erp15, dump canary_mig_v15.sql
#   canary_migrate.sh 16 canary_mig_v15.sql -> site canarymig.localhost on erp16, dump canary_mig_v16.sql
# The input dump comes from the previous version; `bench migrate` applies ERPNext's patches.
set -euo pipefail
v=$1; src=$2; cd "$(dirname "$0")"
c=erp$v-backend-1; dbc=erp$v-db-1; site=canarymig.localhost
dumpcli=$([ "$v" = 16 ] && echo mariadb-dump || echo mysqldump)
if ! docker exec "$c" test -d "sites/$site"; then
  opts="--admin-password=admin --db-root-password=admin --install-app erpnext"
  help=$(docker exec "$c" bench new-site --help)
  if grep -q mariadb-user-host-login-scope <<<"$help"; then opts="$opts --mariadb-user-host-login-scope=%";
  elif grep -q no-mariadb-socket <<<"$help"; then opts="$opts --no-mariadb-socket"; fi
  grep -q db-root-username <<<"$help" && opts="$opts --db-root-username=root"
  docker exec "$c" bash -lc "bench new-site $site $opts" > "canary_mig_newsite_v$v.log" 2>&1
fi
docker cp "$src" "$c:/tmp/canary_src.sql"
docker exec "$c" bash -lc "bench --site $site restore /tmp/canary_src.sql --db-root-password admin --db-root-username root --force" > "canary_mig_restore_v$v.log" 2>&1 \
  || docker exec "$c" bash -lc "bench --site $site restore /tmp/canary_src.sql --db-root-password admin --force" >> "canary_mig_restore_v$v.log" 2>&1
docker exec "$c" bash -lc "bench --site $site migrate" > "canary_mig_migrate_v$v.log" 2>&1
docker exec "$c" bash -lc "bench --site $site clear-cache"
db=$(docker exec "$c" cat "sites/$site/site_config.json" | python3 -c 'import json,sys;print(json.load(sys.stdin)["db_name"])')
docker exec "$dbc" $dumpcli -uroot -padmin --single-transaction "$db" > "canary_mig_v$v.sql"
sha256sum "$src" "canary_mig_v$v.sql"
