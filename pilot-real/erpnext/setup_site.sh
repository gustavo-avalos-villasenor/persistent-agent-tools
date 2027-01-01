#!/usr/bin/env bash
# Usage: setup_site.sh 14|15|16   -> configures and creates site "erp.localhost" with ERPNext
set -euo pipefail
v=$1; cd "$(dirname "$0")"
declare -A IMG=([14]=frappe/erpnext:v14.92.12 [15]=frappe/erpnext:v15.126.0 [16]=frappe/erpnext:v16.60.0)
export ERP_IMAGE=${IMG[$v]} ERP_PORT=81$v
[ "$v" = 16 ] && export DB_IMAGE=mariadb:11.8
docker compose -p erp$v up -d db redis-cache redis-queue
sleep 15
docker compose -p erp$v run --rm --no-deps backend bash -c '
  ls -1 apps > sites/apps.txt
  bench set-config -g db_host db; bench set-config -gp db_port 3306
  bench set-config -g redis_cache redis://redis-cache:6379
  bench set-config -g redis_queue redis://redis-queue:6379
  bench set-config -g redis_socketio redis://redis-queue:6379
  bench set-config -gp socketio_port 9000'
docker compose -p erp$v run --rm --no-deps backend bash -c '
  wait-for-it -t 120 db:3306
  opts="--admin-password=admin --db-root-password=admin --install-app erpnext --set-default"
  if bench new-site --help | grep -q mariadb-user-host-login-scope; then opts="$opts --mariadb-user-host-login-scope=%";
  elif bench new-site --help | grep -q no-mariadb-socket; then opts="$opts --no-mariadb-socket"; fi
  if bench new-site --help | grep -q db-root-username; then opts="$opts --db-root-username=root"; fi
  bench new-site erp.localhost $opts'
docker compose -p erp$v up -d backend queue
