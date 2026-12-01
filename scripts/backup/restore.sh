#!/bin/sh
# Palauttaa tietokannan varmuuskopiosta (ADR-009). Ajetaan backup-kontissa: make restore FILE=...
# Korvaa tietokannan nykyisen sisällön kopion sisällöllä.
set -eu

if [ $# -ne 1 ]; then
  echo "Käyttö: restore.sh backlog-YYYYMMDDTHHMMSSZ.dump" >&2
  exit 2
fi

file="/backups/$(basename "$1")"
if [ ! -f "$file" ]; then
  echo "VIRHE: kopiota $file ei löydy" >&2
  exit 1
fi

pg_restore --clean --if-exists --no-owner --single-transaction --exit-on-error \
  --dbname="$PGDATABASE" "$file"
echo "Palautettu: $(basename "$file")"
