#!/bin/sh
# Backup-palvelun pääsilmukka: kopio heti käynnistyessä ja sitten väliajoin (ADR-009).
set -eu

while :; do
  /scripts/backup.sh || echo "VIRHE: varmuuskopiointi epäonnistui" >&2
  sleep "${BACKUP_INTERVAL_SECONDS:-86400}"
done
