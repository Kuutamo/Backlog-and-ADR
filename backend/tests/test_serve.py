"""Tuotantoajon sovellus: frontend juuressa ja rajapinta polussa /api (ADR-009)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from api.db import get_session
from api.main import app as api_app
from api.serve import create_app


@pytest.fixture
def static_dir(tmp_path: Path) -> Path:
    (tmp_path / "index.html").write_text(
        "<!doctype html><title>Backlog ja ADR</title>", encoding="utf-8"
    )
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    return tmp_path


@pytest.fixture
def prod_client(static_dir: Path, session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    def override_get_session() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    api_app.dependency_overrides[get_session] = override_get_session
    with TestClient(create_app(static_dir)) as client:
        yield client
    api_app.dependency_overrides.clear()


def test_frontend_is_served_from_root(prod_client: TestClient) -> None:
    response = prod_client.get("/")

    assert response.status_code == 200
    assert "<title>Backlog ja ADR</title>" in response.text
    assert prod_client.get("/assets/app.js").status_code == 200


def test_api_is_served_under_api_prefix(prod_client: TestClient) -> None:
    assert prod_client.get("/api/health").json() == {"status": "ok", "database": "ok"}

    created = prod_client.post("/api/stories", json={"title": "Tuotannon tarina"})
    assert created.status_code == 201
    assert [story["title"] for story in prod_client.get("/api/stories").json()] == [
        "Tuotannon tarina"
    ]


def test_api_documentation_works_under_prefix(prod_client: TestClient) -> None:
    assert "swagger" in prod_client.get("/api/docs").text.lower()
    assert prod_client.get("/api/openapi.json").json()["info"]["title"] == "Backlog and ADR API"


def test_unknown_path_returns_404(prod_client: TestClient) -> None:
    assert prod_client.get("/ei-ole").status_code == 404


def test_without_static_dir_only_api_is_served(session_factory: sessionmaker[Session]) -> None:
    with TestClient(create_app(None)) as client:
        assert client.get("/").status_code == 404
        assert client.get("/api/openapi.json").status_code == 200
