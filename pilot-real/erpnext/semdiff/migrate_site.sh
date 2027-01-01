#!/usr/bin/env bash
# Restore a dump into SITE on the erpV stack, run the vendor upgrade (`bench migrate`), dump the result.
#   migrate_site.sh V SRC_DUMP SITE OUT_DUMP
set -euo pipefail
v=$1; src=$2; site=$3; out=$4; cd "$(dirname "$0")"
c=erp$v-backend-1; dbc=erp$v-db-1
dumpcli=$([ "$v" = 16 ] && echo mariadb-dump || echo mysqldump)
if ! docker exec "$c" test -d "sites/$site"; then
  opts="--admin-password=admin --db-root-password=admin --install-app erpnext"
  help=$(docker exec "$c" bench new-site --help)
  if grep -q mariadb-user-host-login-scope <<<"$help"; then opts="$opts --mariadb-user-host-login-scope=%";
  elif grep -q no-mariadb-socket <<<"$help"; then opts="$opts --no-mariadb-socket"; fi
  grep -q db-root-username <<<"$help" && opts="$opts --db-root-username=root"
  docker exec "$c" bash -lc "bench new-site $site $opts" > "log_newsite_${site}_v$v.log" 2>&1
fi
docker cp "$src" "$c:/tmp/semdiff_src.sql"
docker exec "$c" bash -lc "bench --site $site restore /tmp/semdiff_src.sql --db-root-password admin --db-root-username root --force" > "log_restore_${site}_v$v.log" 2>&1 \
  || docker exec "$c" bash -lc "bench --site $site restore /tmp/semdiff_src.sql --db-root-password admin --force" >> "log_restore_${site}_v$v.log" 2>&1
docker exec "$c" bash -lc "bench --site $site migrate" > "log_migrate_${site}_v$v.log" 2>&1
docker exec "$c" bash -lc "bench --site $site clear-cache"
db=$(docker exec "$c" cat "sites/$site/site_config.json" | python3 -c 'import json,sys;print(json.load(sys.stdin)["db_name"])')
docker exec "$dbc" $dumpcli -uroot -padmin --single-transaction "$db" > "$out"
sha256sum "$src" "$out"
