"""B-02: Tuoteomistajana voin muokata ja poistaa tarinan.

B-05 (osa): tarinan tilan voi vaihtaa, ja se tallentuu.
"""

import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient


def create_story(client: TestClient, **overrides: Any) -> dict[str, Any]:
    payload = {"title": "Alkuperäinen", "description": "Kuvaus", **overrides}
    response = client.post("/projects/backlog-and-adr/stories", json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def test_new_story_starts_in_backlog(client: TestClient) -> None:
    assert create_story(client)["status"] == "backlog"


def test_edit_title_and_description(client: TestClient) -> None:
    """Hyväksymiskriteeri: muutos näkyy heti (vastauksessa ja listassa)."""
    story = create_story(client)

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}",
        json={"title": "  Uusi otsikko ", "description": "Uusi"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Uusi otsikko"
    assert response.json()["description"] == "Uusi"
    listed = client.get("/projects/backlog-and-adr/stories").json()
    assert [(s["title"], s["description"]) for s in listed] == [("Uusi otsikko", "Uusi")]


def test_partial_update_keeps_other_fields(client: TestClient) -> None:
    story = create_story(client)

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"status": "in_progress"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "in_progress"
    assert body["title"] == "Alkuperäinen"
    assert body["description"] == "Kuvaus"
    assert body["created_at"] == story["created_at"]


@pytest.mark.parametrize("status", ["backlog", "in_progress", "done"])
def test_status_can_be_set_to_any_value(client: TestClient, status: str) -> None:
    story = create_story(client)

    client.patch(f"/projects/backlog-and-adr/stories/{story['id']}", json={"status": status})

    assert client.get("/projects/backlog-and-adr/stories").json()[0]["status"] == status


def test_unknown_status_is_rejected(client: TestClient) -> None:
    story = create_story(client)

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"status": "archived"}
    )

    assert response.status_code == 422


def test_description_can_be_cleared(client: TestClient) -> None:
    story = create_story(client)

    for empty in (None, "", "   "):
        response = client.patch(
            f"/projects/backlog-and-adr/stories/{story['id']}", json={"description": empty}
        )
        assert response.status_code == 200
        assert response.json()["description"] is None


@pytest.mark.parametrize(
    "title", [None, "", "   ", "x" * 201], ids=["null", "tyhja", "valilyonnit", "liian-pitka"]
)
def test_title_cannot_be_emptied(client: TestClient, title: str | None) -> None:
    story = create_story(client)

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"title": title}
    )

    assert response.status_code == 422
    assert client.get("/projects/backlog-and-adr/stories").json()[0]["title"] == "Alkuperäinen"


def test_edit_missing_story_returns_404(client: TestClient) -> None:
    response = client.patch(
        f"/projects/backlog-and-adr/stories/{uuid.uuid4()}", json={"title": "Ei ole"}
    )

    assert response.status_code == 404


def test_delete_story(client: TestClient) -> None:
    kept = create_story(client, title="Jää")
    removed = create_story(client, title="Poistuu")

    response = client.delete(f"/projects/backlog-and-adr/stories/{removed['id']}")

    assert response.status_code == 204
    assert [s["id"] for s in client.get("/projects/backlog-and-adr/stories").json()] == [kept["id"]]


def test_delete_missing_story_returns_404(client: TestClient) -> None:
    assert client.delete(f"/projects/backlog-and-adr/stories/{uuid.uuid4()}").status_code == 404
