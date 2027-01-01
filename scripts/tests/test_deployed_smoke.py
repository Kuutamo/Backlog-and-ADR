"""Julkaistun ympäristön savutestin testit (D-11, ADR-013).

Savutesti ajetaan oikeasti, mutta julkaistun palvelun tilalla on paikallinen valepalvelin, joka
toteuttaa savutestin käyttämät rajapinnat muistissa ja vaatii tunnuksen kuten IAP.
"""

import json
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

from tools.deployed_smoke import (
    SMOKE_ADR_TITLE,
    SMOKE_PREFIX,
    SmokeTestError,
    main,
    run_smoke_test,
)

TOKEN = "testitunnus"
COMMIT = "abc1234def"


@dataclass
class FakeApp:
    """Julkaistun sovelluksen tila ja vikatilat."""

    stories: dict[str, dict[str, Any]] = field(default_factory=dict)
    adrs: list[dict[str, Any]] = field(default_factory=list)
    requests: list[tuple[str, str, str | None]] = field(default_factory=list)
    unauthorized_responses: int = 0
    health_status: int = 200
    lose_created_stories: bool = False
    ignore_adr_updates: bool = False
    posted_story_titles: list[str] = field(default_factory=list)
    next_story_id: int = 1

    def add_adr(self, title: str, status: str = "proposed") -> dict[str, Any]:
        number = len(self.adrs) + 1
        adr = {
            "number": number,
            "identifier": f"ADR-{number:03d}",
            "title": title,
            "context": "alku",
            "decision": "alku",
            "status": status,
        }
        self.adrs.append(adr)
        return adr


def _handler(app: FakeApp) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def _send(self, status: int, body: Any = None, content_type: str = "json") -> None:
            if content_type == "html":
                data = str(body).encode()
                mime = "text/html"
            else:
                data = b"" if body is None else json.dumps(body).encode()
                mime = "application/json"
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            parsed: dict[str, Any] = json.loads(self.rfile.read(length) or b"{}")
            return parsed

        def _handle(self, method: str) -> None:
            app.requests.append((method, self.path, self.headers.get("Authorization")))
            if self.headers.get("Authorization") != f"Bearer {TOKEN}":
                self._send(401, {"detail": "IAP: tunnus puuttuu"})
                return
            if app.unauthorized_responses > 0:
                app.unauthorized_responses -= 1
                self._send(403, {"detail": "IAP: oikeus ei ole vielä voimassa"})
                return
            self._route(method)

        def _route(self, method: str) -> None:
            path = self.path
            if method == "GET" and path == "/":
                self._send(200, "<html><title>Backlog ja ADR</title></html>", "html")
            elif method == "GET" and path == "/api/health":
                ok = app.health_status == 200
                self._send(app.health_status, {"status": "ok" if ok else "error"})
            elif method == "POST" and path == "/api/projects/backlog-and-adr/stories":
                story_id = f"id-{app.next_story_id}"
                app.next_story_id += 1
                story = {"id": story_id, "title": self._body()["title"]}
                app.posted_story_titles.append(story["title"])
                if not app.lose_created_stories:
                    app.stories[story_id] = story
                self._send(201, story)
            elif method == "GET" and path == "/api/projects/backlog-and-adr/stories":
                self._send(200, list(app.stories.values()))
            elif method == "DELETE" and path.startswith("/api/projects/backlog-and-adr/stories/"):
                story_id = path.removeprefix("/api/projects/backlog-and-adr/stories/")
                if app.stories.pop(story_id, None) is None:
                    self._send(404, {"detail": "Tarinaa ei löydy"})
                else:
                    self._send(204)
            elif method == "GET" and path == "/api/projects/backlog-and-adr/adrs":
                self._send(200, app.adrs)
            elif method == "POST" and path == "/api/projects/backlog-and-adr/adrs":
                body = self._body()
                adr = app.add_adr(body["title"])
                adr.update(context=body["context"], decision=body["decision"])
                self._send(201, adr)
            elif path.startswith("/api/projects/backlog-and-adr/adrs/"):
                self._adr(method, int(path.removeprefix("/api/projects/backlog-and-adr/adrs/")))
            else:
                self._send(404, {"detail": "Ei löydy"})

        def _adr(self, method: str, number: int) -> None:
            if not 1 <= number <= len(app.adrs):
                self._send(404, {"detail": "ADR:ää ei löydy"})
                return
            adr = app.adrs[number - 1]
            if method == "PATCH":
                if adr["status"] != "proposed":
                    self._send(409, {"detail": "Vain ehdotettua ADR:ää voi muokata"})
                    return
                body = self._body()
                if not app.ignore_adr_updates:
                    adr.update(body)
            self._send(200, adr)

    # http.server etsii käsittelijät nimillä do_GET, do_POST jne.
    for method in ("GET", "POST", "PATCH", "DELETE"):
        setattr(Handler, f"do_{method}", lambda self, m=method: self._handle(m))
    return Handler


@pytest.fixture
def app() -> FakeApp:
    return FakeApp()


@pytest.fixture
def base_url(app: FakeApp) -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def _run(base_url: str, commit: str = COMMIT, **kwargs: Any) -> list[str]:
    options: dict[str, Any] = {"wait_seconds": 2.0, "retry_interval": 0.05}
    options.update(kwargs)
    return run_smoke_test(base_url, TOKEN, commit, **options)


def test_first_run_creates_smoke_adr_and_removes_story(base_url: str, app: FakeApp) -> None:
    _run(base_url)

    assert [adr["title"] for adr in app.adrs] == [SMOKE_ADR_TITLE]
    assert COMMIT in app.adrs[0]["context"]
    assert app.stories == {}, "savutestin tarina jäi testikäyttäjien dataan"
    created = [path for method, path, _ in app.requests if method == "POST"]
    assert "/api/projects/backlog-and-adr/stories" in created


def test_every_request_carries_the_token(base_url: str, app: FakeApp) -> None:
    _run(base_url)

    assert app.requests
    assert all(auth == f"Bearer {TOKEN}" for _, _, auth in app.requests)


def test_story_title_is_recognisable(base_url: str, app: FakeApp) -> None:
    _run(base_url)

    assert app.posted_story_titles == [f"{SMOKE_PREFIX} {COMMIT}"]
    assert SMOKE_ADR_TITLE.startswith(SMOKE_PREFIX)


def test_later_runs_reuse_the_same_smoke_adr(base_url: str, app: FakeApp) -> None:
    app.add_adr("Testikäyttäjän päätös")

    _run(base_url)
    _run(base_url, commit="fedcba9")

    smoke_adrs = [adr for adr in app.adrs if adr["title"] == SMOKE_ADR_TITLE]
    assert len(smoke_adrs) == 1, "ADR-numerosarja kasvaa jokaisella julkaisulla"
    assert "fedcba9" in smoke_adrs[0]["context"]
    assert app.adrs[0]["context"] == "alku", "testikäyttäjän ADR:ää muokattiin"


def test_creates_new_smoke_adr_if_old_one_is_no_longer_editable(
    base_url: str, app: FakeApp
) -> None:
    app.add_adr(SMOKE_ADR_TITLE, status="accepted")

    _run(base_url)

    proposed = [a for a in app.adrs if a["title"] == SMOKE_ADR_TITLE and a["status"] == "proposed"]
    assert len(proposed) == 1
    assert COMMIT in proposed[0]["context"]


def test_story_missing_after_save_fails(base_url: str, app: FakeApp) -> None:
    app.lose_created_stories = True

    with pytest.raises(SmokeTestError, match="tarina"):
        _run(base_url)


def test_adr_update_not_saved_fails(base_url: str, app: FakeApp) -> None:
    app.add_adr(SMOKE_ADR_TITLE)
    app.ignore_adr_updates = True

    with pytest.raises(SmokeTestError, match="ADR"):
        _run(base_url)


def test_story_is_removed_even_if_a_later_step_fails(base_url: str, app: FakeApp) -> None:
    app.add_adr(SMOKE_ADR_TITLE)
    app.ignore_adr_updates = True

    with pytest.raises(SmokeTestError):
        _run(base_url)

    assert app.stories == {}


def test_failing_health_fails_with_url(base_url: str, app: FakeApp) -> None:
    app.health_status = 503

    with pytest.raises(SmokeTestError, match="/api/health"):
        _run(base_url, wait_seconds=0.3)


def test_waits_until_iap_access_is_in_effect(base_url: str, app: FakeApp) -> None:
    app.unauthorized_responses = 3  # IAM-oikeuden voimaantulo kestää hetken

    _run(base_url)

    assert app.stories == {}


def test_main_requires_token(monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    monkeypatch.delenv("SMOKE_TOKEN", raising=False)

    code = main(["--url", "http://127.0.0.1:1", "--commit", COMMIT])

    assert code == 2
    assert "SMOKE_TOKEN" in capsys.readouterr().out


def test_main_reports_failure_as_github_error(
    base_url: str, app: FakeApp, monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    app.health_status = 503
    monkeypatch.setenv("SMOKE_TOKEN", TOKEN)

    code = main(["--url", base_url, "--commit", COMMIT, "--wait-seconds", "0.3"])

    assert code == 1
    assert "::error::" in capsys.readouterr().out


def test_main_succeeds(base_url: str, monkeypatch: pytest.MonkeyPatch, capsys: Any) -> None:
    monkeypatch.setenv("SMOKE_TOKEN", TOKEN)

    code = main(["--url", base_url + "/", "--commit", COMMIT, "--wait-seconds", "2"])

    output = capsys.readouterr().out
    assert code == 0, output
    assert TOKEN not in output, "tunnus ei saa näkyä lokissa"
