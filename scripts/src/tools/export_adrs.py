"""ADR:ien vienti Markdown-tiedostoiksi (A-05).

Hakee ADR:t sovelluksen REST-rajapinnasta ja kirjoittaa yhden tiedoston jokaista ADR:ää
kohden, nimettynä numeron ja otsikon mukaan (``0001-teknologiapino.md``). Skriptit eivät
importtaa backendia, joten rajapinta on ainoa riippuvuus.

Käyttö: ``uv run export-adrs --url http://localhost:8000 --project uto --out adr-vienti``

ADR:t numeroidaan projekteittain, joten vienti tehdään aina yhdestä projektista (ADR-017).
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import TypedDict

from tools.naming import adr_filename

DEFAULT_URL = "http://localhost:8000"
DEFAULT_PROJECT = "backlog-and-adr"
DEFAULT_OUT = Path("adr-vienti")
TIMEOUT_SECONDS = 10

STATUS_LABELS = {
    "proposed": "Ehdotettu",
    "accepted": "Hyväksytty",
    "rejected": "Hylätty",
    "superseded": "Korvattu",
}

_EXPORTED_FILE = re.compile(r"^(\d{4})-.+\.md$")


class AdrData(TypedDict):
    """ADR rajapinnan muodossa (``AdrRead``). Vain viennin käyttämät kentät."""

    number: int
    identifier: str
    title: str
    context: str
    decision: str
    alternatives: str | None
    consequences: str | None
    tags: list[str]
    status: str
    status_changed_at: str
    superseded_by: int | None
    supersedes: list[int]
    created_at: str


def _date(timestamp: str) -> date:
    return datetime.fromisoformat(timestamp).date()


def _identifier(number: int) -> str:
    return f"ADR-{number:03d}"


def _status_line(adr: AdrData) -> str:
    label = STATUS_LABELS.get(adr["status"], adr["status"])
    if adr["superseded_by"] is not None:
        label += f" ({_identifier(adr['superseded_by'])})"
    return label


def render_adr(adr: AdrData) -> str:
    """Muodostaa ADR:n Markdownina samassa muodossa kuin repon ``docs/adr``-tiedostot."""
    created = _date(adr["created_at"])
    changed = _date(adr["status_changed_at"])

    lines = [
        f"# {adr['identifier']}: {adr['title']}",
        "",
        f"- **Tila:** {_status_line(adr)}",
        f"- **Päivämäärä:** {created.isoformat()}",
    ]
    if changed != created:
        lines.append(f"- **Tila muuttui:** {changed.isoformat()}")
    if adr["supersedes"]:
        replaced = ", ".join(_identifier(number) for number in sorted(adr["supersedes"]))
        lines.append(f"- **Korvaa:** {replaced}")
    if adr["tags"]:
        lines.append(f"- **Tagit:** {', '.join(adr['tags'])}")

    sections = [
        ("Konteksti", adr["context"]),
        ("Päätös", adr["decision"]),
        ("Harkitut vaihtoehdot", adr["alternatives"]),
        ("Seuraukset", adr["consequences"]),
    ]
    for heading, body in sections:
        if body:
            lines += ["", f"## {heading}", "", body.strip()]
    return "\n".join(lines) + "\n"


def export_adrs(adrs: Iterable[AdrData], out_dir: Path) -> list[Path]:
    """Kirjoittaa ADR:t kansioon ja palauttaa kirjoitetut tiedostot.

    Jos ADR:n otsikko on muuttunut, saman numeron vanha tiedosto poistetaan, jotta
    jokaisella ADR:llä on tasan yksi tiedosto. Muihin tiedostoihin ei kosketa.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for adr in adrs:
        target = out_dir / adr_filename(adr["number"], adr["title"])
        for existing in out_dir.iterdir():
            match = _EXPORTED_FILE.match(existing.name)
            if match and int(match.group(1)) == adr["number"] and existing != target:
                existing.unlink()
        target.write_text(render_adr(adr), encoding="utf-8")
        written.append(target)
    return written


def fetch_adrs(base_url: str, project: str = DEFAULT_PROJECT) -> list[AdrData]:
    """Hakee projektin kaikki ADR:t rajapinnasta numerojärjestyksessä."""
    url = f"{base_url.rstrip('/')}/projects/{urllib.parse.quote(project)}/adrs"
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:
        adrs: list[AdrData] = json.load(response)
    return sorted(adrs, key=lambda adr: adr["number"])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="export-adrs", description="Vie ADR:t Markdown-tiedostoiksi (A-05)."
    )
    parser.add_argument(
        "--url", default=DEFAULT_URL, help=f"Rajapinnan osoite (oletus {DEFAULT_URL})"
    )
    parser.add_argument(
        "--project",
        default=DEFAULT_PROJECT,
        help=f"Projektin tunniste (oletus {DEFAULT_PROJECT})",
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help=f"Kohdekansio (oletus {DEFAULT_OUT})"
    )
    args = parser.parse_args(argv)

    try:
        adrs = fetch_adrs(args.url, args.project)
    except (urllib.error.URLError, OSError, ValueError) as error:
        print(
            f"Virhe: projektin {args.project} ADR:iä ei saatu haettua osoitteesta {args.url}: "
            f"{error}",
            file=sys.stderr,
        )
        return 1

    written = export_adrs(adrs, args.out)
    print(f"Vietiin projektin {args.project} {len(written)} ADR:ää kansioon {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
