"""A-04: Tiimin jäsenenä voin hakea ADR:iä tekstillä, tilalla ja tageilla (ADR-015)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient


def create_adr(client: TestClient, **overrides: Any) -> dict[str, Any]:
    data = {"title": "Otsikko", "context": "Konteksti", "decision": "Valinta", **overrides}
    response = client.post("/projects/backlog-and-adr/adrs", json=data)
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def set_status(client: TestClient, number: int, status: str) -> None:
    assert (
        client.put(
            f"/projects/backlog-and-adr/adrs/{number}/status", json={"status": status}
        ).status_code
        == 200
    )


def search(client: TestClient, **params: Any) -> list[int]:
    response = client.get("/projects/backlog-and-adr/adrs", params=params)
    assert response.status_code == 200, response.text
    return [adr["number"] for adr in response.json()]


# --- Tekstihaku ---


@pytest.mark.parametrize("field", ["title", "context", "decision", "alternatives", "consequences"])
def test_text_matches_title_and_all_content(client: TestClient, field: str) -> None:
    """Hyväksymiskriteeri: haku palauttaa osumat otsikosta ja sisällöstä."""
    create_adr(client)
    create_adr(client, **{field: "Tallennus PostgreSQL-kantaan"})

    assert search(client, q="postgresql") == [2]


def test_text_is_case_insensitive_also_with_finnish_letters(client: TestClient) -> None:
    create_adr(client, title="Käyttöönotto")

    assert search(client, q="KÄYTTÖÖN") == [1]


def test_every_word_must_match_but_in_any_field(client: TestClient) -> None:
    create_adr(client, title="Tietokanta", decision="PostgreSQL")
    create_adr(client, title="Tietokanta", decision="SQLite")

    assert search(client, q="  postgresql  tietokanta ") == [1]


@pytest.mark.parametrize("wildcard", ["%", "_", "\\"])
def test_wildcards_are_plain_text(client: TestClient, wildcard: str) -> None:
    create_adr(client, title="Tavallinen")
    create_adr(client, title=f"Kate 100{wildcard}")

    assert search(client, q=wildcard) == [2]


def test_blank_text_returns_all(client: TestClient) -> None:
    create_adr(client)
    create_adr(client)

    assert search(client, q="  ") == [1, 2]


def test_no_match_returns_empty_list(client: TestClient) -> None:
    create_adr(client)

    assert search(client, q="ei löydy") == []


# --- Tila ja tagit ---


def test_status_filter(client: TestClient) -> None:
    for _ in range(3):
        create_adr(client)
    set_status(client, 2, "accepted")
    set_status(client, 3, "rejected")

    assert search(client, status="accepted") == [2]
    assert search(client, status=["accepted", "rejected"]) == [2, 3]


def test_unknown_status_is_rejected(client: TestClient) -> None:
    assert (
        client.get("/projects/backlog-and-adr/adrs", params={"status": "draft"}).status_code == 422
    )


def test_tag_filter_requires_all_given_tags(client: TestClient) -> None:
    create_adr(client, tags=["backend", "data"])
    create_adr(client, tags=["backend"])
    create_adr(client)

    assert search(client, tag="backend") == [1, 2]
    assert search(client, tag=["backend", "data"]) == [1]
    assert search(client, tag=" Backend ") == [1, 2]
    assert search(client, tag="back") == []


def test_filters_are_combined(client: TestClient) -> None:
    create_adr(client, title="Kanta", tags=["data"])
    create_adr(client, title="Kanta", tags=["data"])
    create_adr(client, title="Kanta")
    create_adr(client, title="Muu", tags=["data"])
    for number in (2, 3, 4):
        set_status(client, number, "accepted")

    assert search(client, q="kanta", status="accepted", tag="data") == [2]


# --- Tagien tallennus ---


def test_tags_are_normalized(client: TestClient) -> None:
    adr = create_adr(client, tags=[" Tietoturva ", "backend", "BACKEND", " "])

    assert adr["tags"] == ["backend", "tietoturva"]
    assert client.get("/projects/backlog-and-adr/adrs/1").json()["tags"] == [
        "backend",
        "tietoturva",
    ]


def test_tags_are_optional(client: TestClient) -> None:
    assert create_adr(client)["tags"] == []


@pytest.mark.parametrize(
    "tags", [["x" * 51], [f"t{i}" for i in range(21)], ["a,b"]], ids=["pitka", "liikaa", "pilkku"]
)
def test_invalid_tags_are_rejected(client: TestClient, tags: list[str]) -> None:
    create_adr(client)

    assert (
        client.put("/projects/backlog-and-adr/adrs/1/tags", json={"tags": tags}).status_code == 422
    )


@pytest.mark.parametrize("status", ["proposed", "accepted", "rejected"])
def test_tags_can_be_changed_in_any_status(client: TestClient, status: str) -> None:
    created = create_adr(client, tags=["vanha"])
    if status != "proposed":
        set_status(client, 1, status)
    before = client.get("/projects/backlog-and-adr/adrs/1").json()

    response = client.put("/projects/backlog-and-adr/adrs/1/tags", json={"tags": ["uusi"]})

    assert response.status_code == 200
    assert response.json() == {**before, "tags": ["uusi"]}
    assert response.json()["decision"] == created["decision"]


def test_tags_of_superseded_adr_can_be_changed(client: TestClient) -> None:
    for number in (1, 2):
        create_adr(client)
        set_status(client, number, "accepted")
    client.put(
        "/projects/backlog-and-adr/adrs/1/status", json={"status": "superseded", "superseded_by": 2}
    )

    response = client.put("/projects/backlog-and-adr/adrs/1/tags", json={"tags": ["historia"]})

    assert response.json()["tags"] == ["historia"]
    assert response.json()["superseded_by"] == 2


def test_tags_can_be_removed(client: TestClient) -> None:
    create_adr(client, tags=["vanha"])

    assert (
        client.put("/projects/backlog-and-adr/adrs/1/tags", json={"tags": []}).json()["tags"] == []
    )


def test_tags_of_missing_adr_returns_404(client: TestClient) -> None:
    assert (
        client.put("/projects/backlog-and-adr/adrs/99/tags", json={"tags": []}).status_code == 404
    )
