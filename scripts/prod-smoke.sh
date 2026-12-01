#!/usr/bin/env bash
# Tuotantoajon savutesti (ADR-009): buildaa kuvan, käynnistää pinon tyhjästä erillisellä
# projektinimellä ja tarkistaa käyttöliittymän, rajapinnan, varmuuskopion, palautuksen ja
# ADR-viennin. Ei koske omaan tuotantoajoon (eri projekti, portti ja kopiokansio).
# Käyttö: scripts/prod-smoke.sh   (tai make prod-smoke)
set -euo pipefail

cd "$(dirname "$0")/.."

WORK_DIR="$(mktemp -d)"
export POSTGRES_PASSWORD=savutesti
export APP_BIND=127.0.0.1
export APP_PORT=${SMOKE_PORT:-18080}
export BACKUP_DIR="$WORK_DIR/backups"
BACKUP_UID=$(id -u)
BACKUP_GID=$(id -g)
export BACKUP_UID BACKUP_GID
mkdir -p "$BACKUP_DIR"

PROD=(docker compose -p backlog-prod-smoke -f compose.prod.yml --env-file /dev/null)
URL="http://127.0.0.1:$APP_PORT"

cleanup() {
  local status=$?
  if [[ $status -ne 0 ]]; then
    echo "::group::Tuotantopinon lokit"
    "${PROD[@]}" logs 2>/dev/null || true
    echo "::endgroup::"
  fi
  "${PROD[@]}" down --volumes >/dev/null 2>&1 || true
  rm -rf -- "${WORK_DIR:?}"
  exit "$status"
}
trap cleanup EXIT

expect() {
  local url=$1 expected=$2 body
  body=$(curl -fsS "$url")
  if [[ $body != *"$expected"* ]]; then
    echo "VIRHE: $url ei sisältänyt tekstiä: $expected"
    echo "$body"
    return 1
  fi
  echo "OK: $url"
}

echo "1/5 Käynnistys yhdellä komennolla"
"${PROD[@]}" up -d --build --wait
expect "$URL/" "<title>Backlog ja ADR</title>"
expect "$URL/api/health" '"database":"ok"'
expect "$URL/api/docs" "swagger"

echo "2/5 ADR tallentuu"
curl -fsS -X POST "$URL/api/adrs" -H "Content-Type: application/json" \
  -d '{"title":"Ennen kopiota","context":"Savutesti","decision":"Säilyy"}' >/dev/null
expect "$URL/api/adrs/1" '"identifier":"ADR-001"'

echo "3/5 Varmuuskopio"
"${PROD[@]}" exec -T backup /scripts/backup.sh
# Backup-palvelu ottaa myös oman kopion käynnistyessään, joten valitaan uusin.
dump=$(find "$BACKUP_DIR" -name 'backlog-*.dump' | sort | tail -n 1)
echo "Kopio: $(basename "$dump")"

echo "4/5 Palautus poistaa kopion jälkeen tehdyt muutokset"
curl -fsS -X POST "$URL/api/adrs" -H "Content-Type: application/json" \
  -d '{"title":"Kopion jälkeen","context":"Savutesti","decision":"Katoaa"}' >/dev/null
"${PROD[@]}" stop app
"${PROD[@]}" exec -T backup /scripts/restore.sh "$(basename "$dump")"
"${PROD[@]}" up -d --wait app
count=$(curl -fsS "$URL/api/adrs" | grep -o '"identifier"' | wc -l)
if [[ $count -ne 1 ]]; then
  echo "VIRHE: palautuksen jälkeen odotettiin 1 ADR, saatiin $count"
  exit 1
fi
echo "OK: palautuksen jälkeen 1 ADR"

echo "5/5 ADR-vienti Markdowniksi"
uv run export-adrs --url "$URL/api" --out "$WORK_DIR/adr-vienti"
grep -q "^# ADR-001: Ennen kopiota" "$WORK_DIR/adr-vienti/0001-ennen-kopiota.md"
echo "OK: 0001-ennen-kopiota.md"

echo "Tuotantoajon savutesti läpi: käynnistys, kopio, palautus ja vienti toimivat."
