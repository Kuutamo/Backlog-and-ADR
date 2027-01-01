"""B-04: Tuoteomistajana voin priorisoida tarinat MoSCoW-asteikolla.

Hyväksymiskriteerit: lista järjestyy prioriteetin mukaan, ja listan voi suodattaa prioriteetilla.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient


def create_story(client: TestClient, title: str, **overrides: Any) -> dict[str, Any]:
    response = client.post("/projects/backlog-and-adr/stories", json={"title": title, **overrides})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def titles(client: TestClient, query: str = "") -> list[str]:
    response = client.get(f"/projects/backlog-and-adr/stories{query}")
    assert response.status_code == 200
    return [story["title"] for story in response.json()]


def test_new_story_is_unprioritized_by_default(client: TestClient) -> None:
    assert create_story(client, "Tarina")["priority"] is None


@pytest.mark.parametrize("priority", ["must", "should", "could", "wont"])
def test_priority_can_be_given_on_creation(client: TestClient, priority: str) -> None:
    assert create_story(client, "Tarina", priority=priority)["priority"] == priority


def test_priority_can_be_changed_and_cleared(client: TestClient) -> None:
    story = create_story(client, "Tarina", priority="could")

    changed = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"priority": "must"}
    )
    assert changed.status_code == 200
    assert changed.json()["priority"] == "must"

    cleared = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"priority": None}
    )
    assert cleared.status_code == 200
    assert cleared.json()["priority"] is None


def test_update_without_priority_keeps_it(client: TestClient) -> None:
    story = create_story(client, "Tarina", priority="should")

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"title": "Uusi"}
    )

    assert response.json()["priority"] == "should"


@pytest.mark.parametrize("priority", ["high", "Must", ""])
def test_unknown_priority_is_rejected(client: TestClient, priority: str) -> None:
    response = client.post(
        "/projects/backlog-and-adr/stories", json={"title": "Tarina", "priority": priority}
    )

    assert response.status_code == 422


def test_list_is_ordered_by_priority(client: TestClient) -> None:
    """Hyväksymiskriteeri: Must, Should, Could, Won't ja lopuksi priorisoimattomat."""
    create_story(client, "Ei priorisoitu")
    create_story(client, "Wont", priority="wont")
    create_story(client, "Could", priority="could")
    create_story(client, "Must", priority="must")
    create_story(client, "Should", priority="should")

    assert titles(client) == ["Must", "Should", "Could", "Wont", "Ei priorisoitu"]


def test_newest_first_within_same_priority(client: TestClient) -> None:
    create_story(client, "Vanha must", priority="must")
    create_story(client, "Should", priority="should")
    create_story(client, "Uusi must", priority="must")

    assert titles(client) == ["Uusi must", "Vanha must", "Should"]


def test_list_can_be_filtered_by_priority(client: TestClient) -> None:
    """Hyväksymiskriteeri: listan voi suodattaa prioriteetilla."""
    create_story(client, "Must", priority="must")
    create_story(client, "Should", priority="should")
    create_story(client, "Ei priorisoitu")

    assert titles(client, "?priority=should") == ["Should"]


def test_filter_accepts_several_priorities(client: TestClient) -> None:
    create_story(client, "Must", priority="must")
    create_story(client, "Should", priority="should")
    create_story(client, "Could", priority="could")

    assert titles(client, "?priority=could&priority=must") == ["Must", "Could"]


def test_filter_with_unknown_priority_is_rejected(client: TestClient) -> None:
    assert client.get("/projects/backlog-and-adr/stories?priority=high").status_code == 422
