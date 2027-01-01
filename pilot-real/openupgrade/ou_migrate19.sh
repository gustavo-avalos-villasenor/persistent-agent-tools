#!/usr/bin/env bash
# Migrate ou_mig18 (Odoo 18, produced by ou_migrate.sh) to 19 with OCA OpenUpgrade 19.0 (src19).
# Result on the db19 server: ou_ref18 (untouched copy) and ou_mig19 (migrated). Filestore in volume ou_data19.
set -euo pipefail
cd "$(dirname "$0")"
SRC=${1:-ou_mig18}; REF=${2:-ou_ref18}; DST=${3:-ou_mig19}
IMG19=odoo@sha256:03a47921f9eef2c225ded1167fe7828465d2b3177883f30d173bb1c3c792949b
docker exec adaptpilot-db18-1 pg_dump -U odoo -Fc "$SRC" > src18_$SRC.dump
for d in "$REF" "$DST"; do
  docker exec adaptpilot-db19-1 dropdb -U odoo --if-exists "$d"
  docker exec adaptpilot-db19-1 createdb -U odoo "$d"
  docker exec -i adaptpilot-db19-1 pg_restore -U odoo -d "$d" --no-owner < src18_$SRC.dump || true
done
docker volume create ou_data19 >/dev/null
docker run --rm -v ou_data:/src:ro -v adaptpilot_odoo18:/src18:ro -v ou_data19:/dst alpine sh -c \
  "mkdir -p /dst/filestore && rm -rf /dst/filestore/$DST && mkdir -p /dst/filestore/$DST && (cp -a /src/filestore/$SRC/. /dst/filestore/$DST/ 2>/dev/null || cp -a /src18/filestore/$SRC/. /dst/filestore/$DST/ 2>/dev/null || true) && chown -R 100:101 /dst"
docker run --rm --network adaptpilot_default -v "$PWD/src19:/ou:ro" -v ou_data19:/var/lib/odoo -u root \
  -e DST="$DST" --entrypoint bash "$IMG19" -c '
    SETUPTOOLS_SCM_PRETEND_VERSION=3.99.0 pip install --quiet --break-system-packages https://github.com/OCA/openupgradelib/archive/3c16e0bf8398e01b038473a60ca7161b0032c5e2.tar.gz >/tmp/pip.log 2>&1 || { cat /tmp/pip.log; exit 3; }
    su odoo -s /bin/bash -c "odoo --db_host db19 --db_user odoo --db_password odoo -d $DST \
      --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/ou \
      --upgrade-path=/ou/openupgrade_scripts/scripts --load=base,web,openupgrade_framework \
      --update all --stop-after-init --log-level=info"' > ou_migrate_19_$DST.log 2>&1
echo "exit $?"
