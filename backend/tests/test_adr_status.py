"""A-02: Arkkitehtina voin vaihtaa ADR:n tilan. ADR:n muokkaus ehdotusvaiheessa (ADR-007)."""

from datetime import datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

VALID_ADR: dict[str, Any] = {
    "title": "Teknologiapino",
    "context": "Tarvitaan backend ja frontend.",
    "decision": "Python ja FastAPI.",
}


def create_adr(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post("/projects/backlog-and-adr/adrs", json={**VALID_ADR, **overrides})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def change_status(client: TestClient, number: int, status: str, **extra: Any) -> Any:
    return client.put(
        f"/projects/backlog-and-adr/adrs/{number}/status", json={"status": status, **extra}
    )


def test_new_adr_is_proposed(client: TestClient) -> None:
    adr = create_adr(client)

    assert adr["status"] == "proposed"
    assert adr["status_changed_at"] == adr["created_at"]
    assert adr["superseded_by"] is None


def test_status_change_and_its_date_are_saved(client: TestClient) -> None:
    """Hyväksymiskriteeri: tilamuutos ja sen päivämäärä tallentuvat."""
    adr = create_adr(client)

    response = change_status(client, 1, "accepted")

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
    saved = client.get("/projects/backlog-and-adr/adrs/1").json()
    assert saved["status"] == "accepted"
    changed_at = datetime.fromisoformat(saved["status_changed_at"])
    assert changed_at > datetime.fromisoformat(adr["created_at"])


def test_proposed_adr_can_be_rejected(client: TestClient) -> None:
    create_adr(client)

    assert change_status(client, 1, "rejected").json()["status"] == "rejected"


def test_superseding_requires_replacing_adr(client: TestClient) -> None:
    create_adr(client)
    change_status(client, 1, "accepted")

    response = change_status(client, 1, "superseded")

    assert response.status_code == 422
    assert client.get("/projects/backlog-and-adr/adrs/1").json()["status"] == "accepted"


def test_accepted_adr_is_superseded_by_accepted_adr(client: TestClient) -> None:
    create_adr(client, title="Vanha")
    create_adr(client, title="Uusi")
    change_status(client, 1, "accepted")
    change_status(client, 2, "accepted")

    response = change_status(client, 1, "superseded", superseded_by=2)

    assert response.status_code == 200
    assert response.json()["status"] == "superseded"
    assert response.json()["superseded_by"] == 2


def test_link_is_visible_in_both_adrs(client: TestClient) -> None:
    """A-03, hyväksymiskriteeri: linkki näkyy molemmissa ADR:issä."""
    for number in (1, 2):
        create_adr(client)
        change_status(client, number, "accepted")

    superseded = change_status(client, 1, "superseded", superseded_by=2).json()

    assert (superseded["superseded_by"], superseded["supersedes"]) == (2, [])
    replacement = client.get("/projects/backlog-and-adr/adrs/2").json()
    assert (replacement["superseded_by"], replacement["supersedes"]) == (None, [1])
    assert [adr["supersedes"] for adr in client.get("/projects/backlog-and-adr/adrs").json()] == [
        [],
        [1],
    ]


def test_adr_can_supersede_several_adrs(client: TestClient) -> None:
    for number in (1, 2, 3):
        create_adr(client)
        change_status(client, number, "accepted")

    change_status(client, 2, "superseded", superseded_by=3)
    change_status(client, 1, "superseded", superseded_by=3)

    assert client.get("/projects/backlog-and-adr/adrs/3").json()["supersedes"] == [1, 2]


def test_chain_shows_only_direct_links(client: TestClient) -> None:
    for number in (1, 2, 3):
        create_adr(client)
        change_status(client, number, "accepted")

    change_status(client, 1, "superseded", superseded_by=2)
    middle = change_status(client, 2, "superseded", superseded_by=3).json()

    assert (middle["superseded_by"], middle["supersedes"]) == (3, [1])
    assert client.get("/projects/backlog-and-adr/adrs/3").json()["supersedes"] == [2]


def test_new_adr_supersedes_nothing(client: TestClient) -> None:
    assert create_adr(client)["supersedes"] == []


@pytest.mark.parametrize(
    ("replacement", "replacement_status"),
    [(1, "accepted"), (2, "proposed"), (99, None)],
    ids=["itse", "ei-hyvaksytty", "ei-olemassa"],
)
def test_replacing_adr_must_be_another_accepted_adr(
    client: TestClient, replacement: int, replacement_status: str | None
) -> None:
    create_adr(client, title="Vanha")
    create_adr(client, title="Uusi")
    change_status(client, 1, "accepted")
    if replacement_status == "accepted":
        change_status(client, 2, "accepted")

    response = change_status(client, 1, "superseded", superseded_by=replacement)

    assert response.status_code == 422
    assert client.get("/projects/backlog-and-adr/adrs/1").json()["status"] == "accepted"


def test_superseded_by_is_only_for_superseded_status(client: TestClient) -> None:
    create_adr(client)
    create_adr(client)

    response = change_status(client, 1, "accepted", superseded_by=2)

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("path", "target"),
    [
        ([], "superseded"),
        (["accepted"], "proposed"),
        (["accepted"], "rejected"),
        (["rejected"], "accepted"),
        (["accepted"], "accepted"),
    ],
    ids=["ehdotettu-korvattu", "hyvaksytty-ehdotettu", "hyvaksytty-hylatty", "hylatty", "sama"],
)
def test_forbidden_transition_returns_409(client: TestClient, path: list[str], target: str) -> None:
    create_adr(client)
    create_adr(client)
    change_status(client, 2, "accepted")
    for status in path:
        change_status(client, 1, status)

    extra = {"superseded_by": 2} if target == "superseded" else {}
    response = change_status(client, 1, target, **extra)

    assert response.status_code == 409
    assert "Tilaa ei voi vaihtaa" in response.json()["detail"]


def test_unknown_status_is_rejected(client: TestClient) -> None:
    create_adr(client)

    assert change_status(client, 1, "draft").status_code == 422


def test_status_change_of_missing_adr_returns_404(client: TestClient) -> None:
    assert change_status(client, 99, "accepted").status_code == 404


def test_proposed_adr_can_be_edited(client: TestClient) -> None:
    create_adr(client, alternatives="Java")

    response = client.patch(
        "/projects/backlog-and-adr/adrs/1",
        json={"decision": "  Python, FastAPI ja SQLAlchemy ", "alternatives": " "},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "Python, FastAPI ja SQLAlchemy"
    assert body["alternatives"] is None
    assert body["title"] == "Teknologiapino"
    assert body["number"] == 1
    assert (
        client.get("/projects/backlog-and-adr/adrs/1").json()["decision"]
        == "Python, FastAPI ja SQLAlchemy"
    )


@pytest.mark.parametrize("field", ["title", "context", "decision"])
@pytest.mark.parametrize("value", [None, "", "   "], ids=["null", "tyhja", "valilyonnit"])
def test_required_fields_cannot_be_emptied(
    client: TestClient, field: str, value: str | None
) -> None:
    create_adr(client)

    response = client.patch("/projects/backlog-and-adr/adrs/1", json={field: value})

    assert response.status_code == 422
    assert client.get("/projects/backlog-and-adr/adrs/1").json()[field] == VALID_ADR[field]


def test_number_and_status_cannot_be_changed_by_editing(client: TestClient) -> None:
    create_adr(client)

    response = client.patch(
        "/projects/backlog-and-adr/adrs/1", json={"number": 5, "status": "accepted"}
    )

    assert response.status_code == 200
    assert response.json()["number"] == 1
    assert response.json()["status"] == "proposed"


@pytest.mark.parametrize("status", ["accepted", "rejected"])
def test_decided_adr_cannot_be_edited(client: TestClient, status: str) -> None:
    create_adr(client)
    change_status(client, 1, status)

    response = client.patch("/projects/backlog-and-adr/adrs/1", json={"title": "Muutettu"})

    assert response.status_code == 409
    assert client.get("/projects/backlog-and-adr/adrs/1").json()["title"] == "Teknologiapino"


def test_edit_missing_adr_returns_404(client: TestClient) -> None:
    assert (
        client.patch("/projects/backlog-and-adr/adrs/99", json={"title": "Ei ole"}).status_code
        == 404
    )
