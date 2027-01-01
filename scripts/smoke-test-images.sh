#!/usr/bin/env bash
# Konttikuvien savutesti (D-02, ADR-011): buildaa backendin ja frontendin kuvat, käynnistää ne
# Docker Composella tietokannan kanssa ja tarkistaa, että sovellus toimii kuvista.
# Edellyttää vain Dockerin. Käyttö: scripts/smoke-test-images.sh   (tai make smoke-images)
set -euo pipefail

cd "$(dirname "$0")/.."

# Oma Compose-projekti: savutestin tietokantavolyymi on erillinen kehitysdatasta (make dev,
# make up), joten siivous (down --volumes) ei hävitä kehittäjän dataa.
export COMPOSE_PROJECT_NAME=backlog-and-adr-smoke-images

# Portit valitaan muiksi kuin kuvien oletusportit, jotta nähdään, että kuvat kuuntelevat
# PORT-muuttujan porttia niin kuin serverless-alustat edellyttävät.
export API_PORT=8001
export WEB_PORT=8081
TIMEOUT_SECONDS=90
COMPOSE=(docker compose --profile app)

cleanup() {
  local status=$?
  if [[ $status -ne 0 ]]; then
    echo "::group::Konttien lokit"
    "${COMPOSE[@]}" logs 2>/dev/null || true
    echo "::endgroup::"
  fi
  "${COMPOSE[@]}" down --volumes >/dev/null 2>&1 || true
  exit "$status"
}
trap cleanup EXIT

# Odottaa, että osoite vastaa ja vastaus sisältää odotetun tekstin.
wait_for() {
  local url=$1 expected=$2 deadline=$((SECONDS + TIMEOUT_SECONDS)) body
  until body=$(curl -fsS "$url" 2>/dev/null) && [[ $body == *"$expected"* ]]; do
    if ((SECONDS >= deadline)); then
      echo "VIRHE: $url ei vastannut odotetusti ${TIMEOUT_SECONDS} sekunnissa (odotettiin: $expected)"
      return 1
    fi
    sleep 1
  done
  echo "OK: $url"
}

# Tarkistaa, että palvelun kontti ei aja prosessiaan root-käyttäjänä.
assert_not_root() {
  local service=$1 uid
  uid=$("${COMPOSE[@]}" exec -T "$service" id -u)
  if [[ $uid == "0" ]]; then
    echo "VIRHE: palvelu $service ajaa root-käyttäjänä"
    return 1
  fi
  echo "OK: $service ajaa käyttäjänä $uid (ei root)"
}

echo "1/4 Kuvien build"
"${COMPOSE[@]}" build

echo "2/4 Tietokanta, migraatiot, backend ja frontend kuvista"
"${COMPOSE[@]}" up -d --wait

echo "3/4 Vastaukset"
wait_for "http://localhost:$API_PORT/health" '"database":"ok"'
wait_for "http://localhost:$WEB_PORT/" "<title>Backlog ja ADR</title>"
wait_for "http://localhost:$WEB_PORT/api/health" '"status":"ok"'

echo "Tarinan tallennus frontendin kautta tietokantaan"
curl -fsS -X POST "http://localhost:$WEB_PORT/api/projects/backlog-and-adr/stories" \
  -H "Content-Type: application/json" \
  -d '{"title":"Kuvan savutestin tarina"}' >/dev/null
wait_for "http://localhost:$WEB_PORT/api/projects/backlog-and-adr/stories" "Kuvan savutestin tarina"

echo "ADR:n tallennus frontendin kautta tietokantaan"
curl -fsS -X POST "http://localhost:$WEB_PORT/api/projects/backlog-and-adr/adrs" \
  -H "Content-Type: application/json" \
  -d '{"title":"Kuvan savutestin päätös","context":"Savutesti","decision":"Tallennetaan"}' \
  >/dev/null
wait_for "http://localhost:$WEB_PORT/api/projects/backlog-and-adr/adrs/1" '"identifier":"ADR-001"'

echo "Frontendin reititys: tuntematon polku palauttaa sovelluksen"
wait_for "http://localhost:$WEB_PORT/jokin/syva/polku" "<title>Backlog ja ADR</title>"

echo "4/4 Ajo ilman root-oikeuksia"
assert_not_root api
assert_not_root web

echo "Kuvien savutesti läpi: kuvat käynnistyvät, kuuntelevat PORT-muuttujan porttia, ajavat ilman"
echo "root-oikeuksia, ja tarina sekä ADR tallentuvat frontendin kautta tietokantaan."
