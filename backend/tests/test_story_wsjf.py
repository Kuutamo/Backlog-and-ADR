"""B-06: Tuoteomistajana voin pisteyttää tarinat WSJF:llä.

Hyväksymiskriteerit: arvo, aikakriittisyys, riskin pieneneminen ja työmäärä syötetään, WSJF
lasketaan automaattisesti, ja listan voi järjestää WSJF:n mukaan. Asteikko on muokattu
Fibonacci 1, 2, 3, 5, 8, 13, 20 (ADR-016).
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

FIELDS = ("business_value", "time_criticality", "risk_reduction", "job_size")


def scores(value: int, time: int, risk: int, size: int) -> dict[str, int]:
    return dict(zip(FIELDS, (value, time, risk, size), strict=True))


def create_story(client: TestClient, title: str, **overrides: Any) -> dict[str, Any]:
    response = client.post("/projects/backlog-and-adr/stories", json={"title": title, **overrides})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def titles(client: TestClient, query: str = "") -> list[str]:
    response = client.get(f"/projects/backlog-and-adr/stories{query}")
    assert response.status_code == 200, response.text
    return [story["title"] for story in response.json()]


def test_new_story_is_unscored_by_default(client: TestClient) -> None:
    story = create_story(client, "Tarina")

    assert all(story[field] is None for field in FIELDS)
    assert story["wsjf"] is None


def test_scores_given_on_creation_compute_wsjf(client: TestClient) -> None:
    """Hyväksymiskriteeri: WSJF = (arvo + aikakriittisyys + riskin pieneneminen) / työmäärä."""
    story = create_story(client, "Tarina", **scores(8, 5, 3, 2))

    assert [story[field] for field in FIELDS] == [8, 5, 3, 2]
    assert story["wsjf"] == 8.0


def test_wsjf_is_rounded_to_two_decimals(client: TestClient) -> None:
    story = create_story(client, "Tarina", **scores(2, 3, 5, 13))

    assert story["wsjf"] == 0.77


def test_wsjf_is_empty_until_all_scores_are_given(client: TestClient) -> None:
    story = create_story(client, "Tarina", business_value=8, time_criticality=5, job_size=2)

    assert story["wsjf"] is None


def test_scores_can_be_changed_and_cleared(client: TestClient) -> None:
    story = create_story(client, "Tarina", **scores(1, 1, 1, 1))

    changed = client.patch(f"/projects/backlog-and-adr/stories/{story['id']}", json={"job_size": 3})
    assert changed.status_code == 200
    assert changed.json()["wsjf"] == 1.0

    cleared = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"risk_reduction": None}
    )
    assert cleared.status_code == 200
    assert cleared.json()["risk_reduction"] is None
    assert cleared.json()["wsjf"] is None


def test_update_without_scores_keeps_them(client: TestClient) -> None:
    story = create_story(client, "Tarina", **scores(8, 5, 3, 2))

    response = client.patch(
        f"/projects/backlog-and-adr/stories/{story['id']}", json={"title": "Uusi"}
    )

    assert response.json()["wsjf"] == 8.0


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("value", [0, 4, 21, -1, 2.5, "8"])
def test_value_outside_scale_is_rejected(client: TestClient, field: str, value: object) -> None:
    response = client.post(
        "/projects/backlog-and-adr/stories", json={"title": "Tarina", field: value}
    )

    assert response.status_code == 422


def test_list_can_be_ordered_by_wsjf(client: TestClient) -> None:
    """Hyväksymiskriteeri: suurin WSJF ensin, pisteyttämättömät viimeisenä."""
    create_story(client, "Ei pisteytetty", priority="must")
    create_story(client, "Pieni", **scores(1, 1, 1, 20))
    create_story(client, "Suuri", **scores(20, 20, 20, 1))
    create_story(client, "Keski", **scores(5, 5, 5, 5))

    assert titles(client, "?sort=wsjf") == ["Suuri", "Keski", "Pieni", "Ei pisteytetty"]


def test_newest_first_within_same_wsjf(client: TestClient) -> None:
    create_story(client, "Suuri", **scores(20, 20, 20, 1))
    create_story(client, "Vanha", **scores(2, 2, 2, 2))
    create_story(client, "Uusi", **scores(1, 1, 1, 1))

    assert titles(client, "?sort=wsjf") == ["Suuri", "Uusi", "Vanha"]


def test_wsjf_order_can_be_combined_with_priority_filter(client: TestClient) -> None:
    create_story(client, "Must suuri", priority="must", **scores(8, 8, 8, 1))
    create_story(client, "Should suuri", priority="should", **scores(20, 20, 20, 1))
    create_story(client, "Must pieni", priority="must", **scores(1, 1, 1, 5))

    assert titles(client, "?sort=wsjf&priority=must") == ["Must suuri", "Must pieni"]


def test_default_order_is_still_priority(client: TestClient) -> None:
    create_story(client, "Could suuri", priority="could", **scores(20, 20, 20, 1))
    create_story(client, "Must pieni", priority="must", **scores(1, 1, 1, 20))

    assert titles(client) == ["Must pieni", "Could suuri"]
    assert titles(client, "?sort=priority") == ["Must pieni", "Could suuri"]


def test_unknown_sort_is_rejected(client: TestClient) -> None:
    assert client.get("/projects/backlog-and-adr/stories?sort=title").status_code == 422
