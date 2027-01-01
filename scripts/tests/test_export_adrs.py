"""A-05: ADR:ien vienti Markdown-tiedostoiksi."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import pytest

from tools.export_adrs import AdrData, export_adrs, fetch_adrs, main, render_adr


def make_adr(
    *,
    number: int = 1,
    title: str = "Teknologiapino",
    alternatives: str | None = None,
    consequences: str | None = None,
    tags: list[str] | None = None,
    status: str = "proposed",
    status_changed_at: str = "2026-12-01T10:00:00Z",
    superseded_by: int | None = None,
    supersedes: list[int] | None = None,
) -> AdrData:
    return AdrData(
        number=number,
        identifier=f"ADR-{number:03d}",
        title=title,
        context="Tarvitaan pino.",
        decision="Python ja React.",
        alternatives=alternatives,
        consequences=consequences,
        tags=tags or [],
        status=status,
        status_changed_at=status_changed_at,
        superseded_by=superseded_by,
        supersedes=supersedes or [],
        created_at="2026-12-01T10:00:00Z",
    )


def test_render_uses_repository_adr_format() -> None:
    text = render_adr(make_adr())

    assert text == (
        "# ADR-001: Teknologiapino\n"
        "\n"
        "- **Tila:** Ehdotettu\n"
        "- **Päivämäärä:** 2026-12-01\n"
        "\n"
        "## Konteksti\n"
        "\n"
        "Tarvitaan pino.\n"
        "\n"
        "## Päätös\n"
        "\n"
        "Python ja React.\n"
    )


def test_render_includes_optional_sections_when_present() -> None:
    text = render_adr(make_adr(alternatives="Java.", consequences="Kaksi kieltä."))

    assert "## Harkitut vaihtoehdot\n\nJava.\n" in text
    assert text.endswith("## Seuraukset\n\nKaksi kieltä.\n")


def test_render_shows_status_change_date_and_superseding_adr() -> None:
    text = render_adr(
        make_adr(status="superseded", superseded_by=4, status_changed_at="2026-12-05T08:00:00Z")
    )

    assert "- **Tila:** Korvattu (ADR-004)\n" in text
    assert "- **Tila muuttui:** 2026-12-05\n" in text


def test_render_lists_superseded_adrs() -> None:
    text = render_adr(make_adr(number=4, status="accepted", supersedes=[1, 2]))

    assert "- **Korvaa:** ADR-001, ADR-002\n" in text


def test_render_lists_tags() -> None:
    text = render_adr(make_adr(tags=["laatu", "teknologia"]))

    assert "- **Tagit:** laatu, teknologia\n" in text


@pytest.mark.parametrize(
    ("status", "label"),
    [("accepted", "Hyväksytty"), ("rejected", "Hylätty"), ("proposed", "Ehdotettu")],
)
def test_render_translates_status(status: str, label: str) -> None:
    assert f"- **Tila:** {label}\n" in render_adr(make_adr(status=status))


def test_export_writes_one_file_per_adr_named_by_number_and_title(tmp_path: Path) -> None:
    adrs = [make_adr(), make_adr(number=2, title="Päätösten jäljitys")]

    written = export_adrs(adrs, tmp_path)

    assert [path.name for path in written] == [
        "0001-teknologiapino.md",
        "0002-paatosten-jaljitys.md",
    ]
    assert sorted(path.name for path in tmp_path.iterdir()) == [path.name for path in written]
    assert (tmp_path / "0001-teknologiapino.md").read_text(encoding="utf-8") == render_adr(adrs[0])


def test_export_creates_missing_directory(tmp_path: Path) -> None:
    out = tmp_path / "uusi" / "kansio"

    export_adrs([make_adr()], out)

    assert (out / "0001-teknologiapino.md").is_file()


def test_export_replaces_file_of_renamed_adr_and_keeps_other_files(tmp_path: Path) -> None:
    (tmp_path / "0001-vanha-otsikko.md").write_text("vanha", encoding="utf-8")
    (tmp_path / "0010-teknologiapino.md").write_text("eri numero", encoding="utf-8")
    (tmp_path / "muistiinpanot.md").write_text("oma", encoding="utf-8")

    export_adrs([make_adr()], tmp_path)

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "0001-teknologiapino.md",
        "0010-teknologiapino.md",
        "muistiinpanot.md",
    ]


class _FakeApi(BaseHTTPRequestHandler):
    # Projektin tunniste → sen ADR:t (ADR-017).
    adrs: dict[str, list[AdrData]] = {}

    def _handle_get(self) -> None:
        project = self.path.removeprefix("/projects/").removesuffix("/adrs")
        if not self.path.startswith("/projects/") or project not in self.adrs:
            self.send_error(404)
            return
        body = json.dumps(self.adrs[project]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: Any) -> None:
        pass


# http.server etsii käsittelijät nimillä do_GET jne.
for _method, _handler in (("GET", _FakeApi._handle_get),):
    setattr(_FakeApi, f"do_{_method}", _handler)


@pytest.fixture
def api_url() -> Iterator[str]:
    # Rajapinta palauttaa ADR:t järjestyksessä, jota vienti ei saa olettaa.
    _FakeApi.adrs = {
        "backlog-and-adr": [make_adr(number=2, title="Lisenssi"), make_adr()],
        "uto": [make_adr(title="Taistelujärjestelmä")],
    }
    server = HTTPServer(("127.0.0.1", 0), _FakeApi)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_fetch_reads_adrs_from_rest_api_in_number_order(api_url: str) -> None:
    adrs = fetch_adrs(api_url + "/")

    assert [adr["number"] for adr in adrs] == [1, 2]


def test_main_exports_from_api_to_given_directory(
    api_url: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status = main(["--url", api_url, "--out", str(tmp_path)])

    assert status == 0
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "0001-teknologiapino.md",
        "0002-lisenssi.md",
    ]
    assert "2 ADR:ää" in capsys.readouterr().out


def test_main_exports_given_project(api_url: str, tmp_path: Path) -> None:
    """ADR:t numeroidaan projekteittain, joten vienti tehdään yhdestä projektista (ADR-017)."""
    status = main(["--url", api_url, "--project", "uto", "--out", str(tmp_path)])

    assert status == 0
    assert [path.name for path in tmp_path.iterdir()] == ["0001-taistelujarjestelma.md"]


def test_main_reports_unknown_project(
    api_url: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status = main(["--url", api_url, "--project", "ei-ole", "--out", str(tmp_path)])

    assert status == 1
    assert "projektin ei-ole" in capsys.readouterr().err


def test_main_reports_unreachable_api(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    status = main(["--url", "http://127.0.0.1:9", "--out", str(tmp_path)])

    assert status == 1
    assert "Virhe" in capsys.readouterr().err
