"""Julkaistun testiympäristön savutesti IAP:n läpi (D-11, ADR-013).

Julkaisutyönkulku ajaa tämän uuden version julkaisun jälkeen. Pyynnöt kulkevat IAP:n läpi
savutestin palvelutilin tunnuksella, joka annetaan ympäristömuuttujassa ``SMOKE_TOKEN``.

Savutestin data erotetaan testikäyttäjien datasta etuliitteellä ``[Savutesti]``:

- Tarina luodaan, luetaan takaisin ja poistetaan aina, myös epäonnistuneen testin jälkeen.
- ADR:iä ei voi poistaa (ADR-005), joten savutesti käyttää aina samaa ehdotettua ADR:ää ja
  muokkaa sitä. Näin numerosarja ei kasva jokaisella julkaisulla.

Moduuli käyttää vain standardikirjastoa, jotta sen voi ajaa ilman virtuaaliympäristöä:
``python3 scripts/src/tools/deployed_smoke.py --url <osoite> --commit <sha>``.
"""

import argparse
import contextlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Sequence
from typing import Any

SMOKE_PREFIX = "[Savutesti]"
SMOKE_ADR_TITLE = f"{SMOKE_PREFIX} Julkaisun tarkistus"
FRONTEND_TITLE = "<title>Backlog ja ADR</title>"
REQUEST_TIMEOUT_SECONDS = 30
# Uusi IAP-oikeus ja kylmäkäynnistys voivat viivästyttää ensimmäistä vastausta minuutteja.
DEFAULT_WAIT_SECONDS = 420.0
DEFAULT_RETRY_INTERVAL = 5.0


class SmokeTestError(Exception):
    """Julkaistu versio ei toimi odotetusti."""


class _Client:
    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self._token = token

    def request(self, method: str, path: str, body: Any = None) -> tuple[int, str]:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
                "Accept": "application/json, text/html",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode(errors="replace")

    def json(self, method: str, path: str, body: Any = None, *, expected: int = 200) -> Any:
        status, text = self.request(method, path, body)
        if status != expected:
            raise SmokeTestError(
                f"{method} {path} palautti {status}, odotettiin {expected}: {text[:200]}"
            )
        return json.loads(text) if text else None


def _wait_until_ready(
    client: _Client, wait_seconds: float, retry_interval: float, log: list[str]
) -> None:
    """Odottaa, että IAP päästää läpi ja sovellus vastaa (etusivu ja backendin /health)."""
    checks = [("/", FRONTEND_TITLE), ("/api/health", '"status":"ok"')]
    deadline = time.monotonic() + wait_seconds
    for path, expected in checks:
        while True:
            try:
                status, text = client.request("GET", path)
            except OSError as error:
                status, text = 0, str(error)
            if status == 200 and expected.replace(" ", "") in text.replace(" ", ""):
                log.append(f"OK: {path}")
                break
            if time.monotonic() >= deadline:
                raise SmokeTestError(
                    f"{client.base_url}{path} ei vastannut odotetusti {wait_seconds:g} sekunnissa "
                    f"(viimeisin vastaus {status}: {text[:200]})"
                )
            time.sleep(min(retry_interval, max(deadline - time.monotonic(), 0)))


def _check_story(client: _Client, commit: str, log: list[str]) -> None:
    title = f"{SMOKE_PREFIX} {commit}"
    story = client.json(
        "POST", "/api/projects/backlog-and-adr/stories", {"title": title}, expected=201
    )
    try:
        stories = client.json("GET", "/api/projects/backlog-and-adr/stories")
        if not any(item.get("id") == story["id"] for item in stories):
            raise SmokeTestError(f"Tallennettu tarina '{title}' ei löydy tarinalistasta")
        log.append(f"OK: tarina '{title}' tallentui")
    except BaseException:
        # Siivotaan, mutta alkuperäinen virhe näytetään, vaikka poisto epäonnistuisi.
        _delete_story_quietly(client, story["id"])
        raise
    client.json("DELETE", f"/api/projects/backlog-and-adr/stories/{story['id']}", expected=204)
    log.append("OK: savutestin tarina poistettu")


def _delete_story_quietly(client: _Client, story_id: str) -> None:
    with contextlib.suppress(OSError):
        client.request("DELETE", f"/api/projects/backlog-and-adr/stories/{story_id}")


def _check_adr(client: _Client, commit: str, log: list[str]) -> None:
    context = f"Savutesti julkaisulle {commit}. Älä muokkaa: julkaisu päivittää tämän."
    adrs = client.json("GET", "/api/projects/backlog-and-adr/adrs")
    existing = [a for a in adrs if a["title"] == SMOKE_ADR_TITLE and a["status"] == "proposed"]
    if existing:
        number = existing[0]["number"]
        client.json("PATCH", f"/api/projects/backlog-and-adr/adrs/{number}", {"context": context})
    else:
        body = {
            "title": SMOKE_ADR_TITLE,
            "context": context,
            "decision": "Julkaisun savutesti tallentaa ja lukee tämän ADR:n (D-11).",
        }
        number = client.json("POST", "/api/projects/backlog-and-adr/adrs", body, expected=201)[
            "number"
        ]
    saved = client.json("GET", f"/api/projects/backlog-and-adr/adrs/{number}")
    if saved["context"] != context:
        raise SmokeTestError(f"ADR {saved['identifier']}: muokkaus ei tallentunut")
    log.append(f"OK: {saved['identifier']} '{SMOKE_ADR_TITLE}' tallentui")


def run_smoke_test(
    base_url: str,
    token: str,
    commit: str,
    *,
    wait_seconds: float = DEFAULT_WAIT_SECONDS,
    retry_interval: float = DEFAULT_RETRY_INTERVAL,
) -> list[str]:
    """Ajaa savutestin ja palauttaa onnistuneet vaiheet. Virheestä nostaa SmokeTestErrorin."""
    client = _Client(base_url, token)
    log: list[str] = []
    _wait_until_ready(client, wait_seconds, retry_interval, log)
    _check_story(client, commit, log)
    _check_adr(client, commit, log)
    return log


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--url", required=True, help="Julkaistun palvelun osoite")
    parser.add_argument("--commit", required=True, help="Julkaistu commit")
    parser.add_argument("--wait-seconds", type=float, default=DEFAULT_WAIT_SECONDS)
    args = parser.parse_args(argv)

    token = os.environ.get("SMOKE_TOKEN", "")
    if not token:
        print("::error::Ympäristömuuttuja SMOKE_TOKEN puuttuu (savutestin palvelutilin tunnus).")
        return 2
    try:
        steps = run_smoke_test(args.url, token, args.commit, wait_seconds=args.wait_seconds)
    except (SmokeTestError, OSError, ValueError, KeyError) as error:
        print(f"::error::Savutesti epäonnistui: {error}")
        return 1
    for step in steps:
        print(step)
    print("Savutesti läpi: julkaistu versio vastaa IAP:n läpi, ja tarina sekä ADR tallentuvat.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
