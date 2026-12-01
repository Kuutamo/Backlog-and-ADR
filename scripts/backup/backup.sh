#!/bin/sh
# Ottaa tietokannasta yhden varmuuskopion ja poistaa vanhimmat (ADR-009).
# Ajetaan backup-kontissa: make backup. Yhteys PG*-ympäristömuuttujista.
set -eu

BACKUP_DIR=${BACKUP_DIR:-/backups}
BACKUP_KEEP=${BACKUP_KEEP:-14}

stamp=$(date -u +%Y%m%dT%H%M%SZ)
target="$BACKUP_DIR/backlog-$stamp.dump"

# Kirjoitetaan ensin väliaikaiseen tiedostoon, jotta keskeytynyt kopio ei näytä valmiilta.
pg_dump --format=custom --no-owner --file="$target.tmp"
mv "$target.tmp" "$target"
echo "Varmuuskopio: $(basename "$target")"

# Säilytetään BACKUP_KEEP uusinta. Nimet ovat aikajärjestyksessä.
ls -1 "$BACKUP_DIR"/backlog-*.dump | sort -r | tail -n +"$((BACKUP_KEEP + 1))" | while read -r old; do
  rm -f "$old"
  echo "Poistettu vanha kopio: $(basename "$old")"
done
