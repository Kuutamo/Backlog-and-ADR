"""B-03: Tuoteomistajana voin lisätä tarinalle hyväksymiskriteerit.

Hyväksymiskriteerit: kriteerejä voi olla useita, ja ne näkyvät tarinan näkymässä listana.
"""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text


def create_story(client: TestClient, **overrides: Any) -> dict[str, Any]:
    payload = {"title": "Tarina", **overrides}
    response = client.post("/projects/backlog-and-adr/stories", json=payload)
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def test_new_story_has_no_criteria_by_default(client: TestClient) -> None:
    assert create_story(client)["acceptance_criteria"] == []


def test_story_can_have_several_criteria_in_order(client: TestClient) -> None:
    """Hyväksymiskriteeri: kriteerejä voi olla useita, ja ne pysyvät annetussa järjestyksessä."""
    criteria = ["Kolmas aakkosissa", "Ensimmäinen", "Toinen"]

    story = create_story(client, acceptance_criteria=criteria)

    assert story["acceptance_criteria"] == criteria
    listed = client.get("/projects/backlog-and-adr/stories").json()
    assert listed[0]["acceptance_criteria"] == criteria


def test_criteria_are_trimmed_and_blank_ones_skipped(client: TestClient) -> None:
    story = create_story(client, acceptance_criteria=["  Reunat pois ", "", "   ", "Toinen"])

    assert story["acceptance_criteria"] == ["Reunat pois", "Toinen"]


def test_update_replaces_criteria(client: TestClient) -> None:
    story = create_story(client, acceptance_criteria=["Vanha 1", "Vanha 2"])

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}",
        json={"acceptance_criteria": ["Uusi", "Vanha 2"]},
    )

    assert response.status_code == 200
    assert response.json()["acceptance_criteria"] == ["Uusi", "Vanha 2"]
    assert client.get("/projects/backlog-and-adr/stories").json()[0]["acceptance_criteria"] == [
        "Uusi",
        "Vanha 2",
    ]


def test_update_without_criteria_keeps_them(client: TestClient) -> None:
    story = create_story(client, acceptance_criteria=["Säilyy"])

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"title": "Uusi otsikko"}
    )

    assert response.json()["acceptance_criteria"] == ["Säilyy"]


def test_empty_list_removes_all_criteria(client: TestClient) -> None:
    story = create_story(client, acceptance_criteria=["Poistuu"])

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"acceptance_criteria": []}
    )

    assert response.json()["acceptance_criteria"] == []


def test_criteria_cannot_be_set_to_null(client: TestClient) -> None:
    story = create_story(client, acceptance_criteria=["Säilyy"])

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"acceptance_criteria": None}
    )

    assert response.status_code == 422
    assert client.get("/projects/backlog-and-adr/stories").json()[0]["acceptance_criteria"] == [
        "Säilyy"
    ]


def test_criteria_belong_to_their_own_story(client: TestClient) -> None:
    first = create_story(client, title="Eka", acceptance_criteria=["Ekan kriteeri"])
    create_story(client, title="Toka", acceptance_criteria=["Tokan kriteeri"])

    client.patch(
        f"/projects/backlog-and-adr/stories/{first['id']}", json={"acceptance_criteria": []}
    )

    by_title = {
        s["title"]: s["acceptance_criteria"]
        for s in client.get("/projects/backlog-and-adr/stories").json()
    }
    assert by_title == {"Eka": [], "Toka": ["Tokan kriteeri"]}


def test_deleting_story_deletes_its_criteria(client: TestClient, engine: Engine) -> None:
    story = create_story(client, acceptance_criteria=["Poistuu mukana"])

    assert client.delete(f"/projects/backlog-and-adr/stories/{story['id']}").status_code == 204

    with engine.connect() as connection:
        remaining = connection.scalar(text("SELECT count(*) FROM acceptance_criteria"))
    assert remaining == 0
