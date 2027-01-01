#!/usr/bin/env bash
# Migrate a copy of the Odoo 17 pilot database to 18 with OCA OpenUpgrade (branch 18.0, commit in src18).
# Result on the db18 server: ou_ref17 (untouched copy of 17) and ou_mig18 (migrated). Filestore copied to
# docker volume ou_data. Runs Odoo 18 (same image digest as the pilot) in a one-off container.
set -euo pipefail
cd "$(dirname "$0")"
IMG18=odoo@sha256:0bd79cf07f59105c5697667c2241b86447e99c6adb036200df0e4e295785bdf3
SRC=${1:-pilot}
docker exec adaptpilot-db17-1 pg_dump -U odoo -Fc "$SRC" > src17.dump
for d in ou_ref17 ou_mig18; do
  docker exec adaptpilot-db18-1 dropdb -U odoo --if-exists "$d"
  docker exec adaptpilot-db18-1 createdb -U odoo "$d"
  docker exec -i adaptpilot-db18-1 pg_restore -U odoo -d "$d" --no-owner < src17.dump || true
done
docker volume create ou_data >/dev/null
docker run --rm -v adaptpilot_odoo17:/src:ro -v ou_data:/dst alpine sh -c \
  "mkdir -p /dst/filestore && rm -rf /dst/filestore/ou_mig18 && cp -a /src/filestore/$SRC /dst/filestore/ou_mig18 && chown -R 100:101 /dst"
docker run --rm --network adaptpilot_default -v "$PWD/src18:/ou:ro" -v ou_data:/var/lib/odoo -u root \
  --entrypoint bash "$IMG18" -c '
    SETUPTOOLS_SCM_PRETEND_VERSION=3.99.0 pip install --quiet --break-system-packages https://github.com/OCA/openupgradelib/archive/3c16e0bf8398e01b038473a60ca7161b0032c5e2.tar.gz >/tmp/pip.log 2>&1 || { cat /tmp/pip.log; exit 3; }
    su odoo -s /bin/bash -c "odoo --db_host db18 --db_user odoo --db_password odoo -d ou_mig18 \
      --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/ou \
      --upgrade-path=/ou/openupgrade_scripts/scripts --load=base,web,openupgrade_framework \
      --update all --stop-after-init --log-level=info"' > ou_migrate_18.log 2>&1
echo "exit $?"; grep -cE "ERROR|CRITICAL" ou_migrate_18.log || true
