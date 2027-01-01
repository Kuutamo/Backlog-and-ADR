"""P-02: Tarinat ja ADR:t kuuluvat projektiin.

Hyväksymiskriteerit: jokainen tarina ja ADR kuuluu yhteen projektiin, polut ovat projektin alla,
jokaisella projektilla on oma ADR-numerosarja, ADR voi korvata vain saman projektin ADR:n, ja
arkistoituun projektiin ei voi lisätä tarinoita eikä ADR:iä (ADR-017).
"""

import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from api.adr import repository
from api.adr.schemas import AdrCreate
from api.projects.models import DEFAULT_PROJECT_ID

DEFAULT = "/projects/backlog-and-adr"
UTO = "/projects/uto"
ADR: dict[str, Any] = {"title": "Päätös", "context": "Konteksti.", "decision": "Päätös."}


@pytest.fixture(autouse=True)
def uto(client: TestClient) -> None:
    response = client.post("/projects", json={"key": "uto", "name": "Uto"})
    assert response.status_code == 201, response.text


def create_story(client: TestClient, project: str, title: str) -> dict[str, Any]:
    response = client.post(f"{project}/stories", json={"title": title})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def create_adr(client: TestClient, project: str, title: str = "Päätös") -> dict[str, Any]:
    response = client.post(f"{project}/adrs", json={**ADR, "title": title})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def story_titles(client: TestClient, project: str) -> list[str]:
    response = client.get(f"{project}/stories")
    assert response.status_code == 200, response.text
    return [story["title"] for story in response.json()]


def archive(client: TestClient, key: str) -> None:
    response = client.put(f"/projects/{key}/archive", json={"archived": True})
    assert response.status_code == 200, response.text


# Tarinat


def test_project_shows_only_its_own_stories(client: TestClient) -> None:
    create_story(client, DEFAULT, "Työkalun tarina")
    create_story(client, UTO, "Pelin tarina")

    assert story_titles(client, DEFAULT) == ["Työkalun tarina"]
    assert story_titles(client, UTO) == ["Pelin tarina"]


def test_story_tells_its_project(client: TestClient) -> None:
    story = create_story(client, UTO, "Pelin tarina")
    project = client.get("/projects/uto").json()

    assert story["project_id"] == project["id"]


def test_story_of_another_project_is_not_found(client: TestClient) -> None:
    story = create_story(client, UTO, "Pelin tarina")
    path = f"{DEFAULT}/stories/{story['id']}"

    assert client.patch(path, json={"title": "Muutos"}).status_code == 404
    assert client.delete(path).status_code == 404
    assert story_titles(client, UTO) == ["Pelin tarina"]


def test_stories_of_unknown_project_are_not_found(client: TestClient) -> None:
    assert client.get("/projects/ei-ole/stories").status_code == 404
    assert client.post("/projects/ei-ole/stories", json={"title": "T"}).status_code == 404


def test_old_paths_are_gone(client: TestClient) -> None:
    """Polut ovat projektin alla (ADR-017)."""
    assert client.get("/stories").status_code == 404
    assert client.get("/adrs").status_code == 404


def test_archived_project_accepts_no_new_stories_but_can_be_read(client: TestClient) -> None:
    story = create_story(client, UTO, "Pelin tarina")
    archive(client, "uto")

    response = client.post(f"{UTO}/stories", json={"title": "Uusi"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Arkistoituun projektiin ei voi lisätä sisältöä"
    assert story_titles(client, UTO) == ["Pelin tarina"]
    edited = client.patch(f"{UTO}/stories/{story['id']}", json={"status": "done"})
    assert edited.status_code == 200


# ADR:t


def test_each_project_has_its_own_adr_numbering(client: TestClient) -> None:
    assert create_adr(client, DEFAULT)["identifier"] == "ADR-001"
    assert create_adr(client, UTO)["identifier"] == "ADR-001"
    assert create_adr(client, UTO)["identifier"] == "ADR-002"
    assert create_adr(client, DEFAULT)["identifier"] == "ADR-002"


def test_adr_number_is_resolved_within_project(client: TestClient) -> None:
    create_adr(client, DEFAULT, "Työkalun päätös")
    create_adr(client, UTO, "Pelin päätös")

    assert client.get(f"{DEFAULT}/adrs/1").json()["title"] == "Työkalun päätös"
    assert client.get(f"{UTO}/adrs/1").json()["title"] == "Pelin päätös"
    assert client.get(f"{UTO}/adrs/2").status_code == 404


def test_project_lists_only_its_own_adrs(client: TestClient) -> None:
    create_adr(client, DEFAULT, "Työkalun päätös")
    create_adr(client, UTO, "Pelin päätös")

    titles = [adr["title"] for adr in client.get(f"{UTO}/adrs").json()]

    assert titles == ["Pelin päätös"]


def test_adr_can_only_be_replaced_by_adr_of_same_project(client: TestClient) -> None:
    create_adr(client, UTO, "Vanha")
    create_adr(client, DEFAULT, "Työkalu 1")
    create_adr(client, DEFAULT, "Työkalu 2")
    for path in (f"{UTO}/adrs/1", f"{DEFAULT}/adrs/2"):
        response = client.put(f"{path}/status", json={"status": "accepted"})
        assert response.status_code == 200, response.text

    # Uton projektissa ei ole ADR-002:ta, vaikka Backlog-and-ADR:ssä on.
    response = client.put(f"{UTO}/adrs/1/status", json={"status": "superseded", "superseded_by": 2})

    assert response.status_code == 422
    assert client.get(f"{UTO}/adrs/1").json()["status"] == "accepted"


def test_replacement_within_project_links_both_adrs(client: TestClient) -> None:
    create_adr(client, DEFAULT, "Työkalu 1")
    create_adr(client, UTO, "Vanha")
    create_adr(client, UTO, "Uusi")
    create_adr(client, DEFAULT, "Työkalu 2")
    for number in (1, 2):
        client.put(f"{UTO}/adrs/{number}/status", json={"status": "accepted"})

    response = client.put(f"{UTO}/adrs/1/status", json={"status": "superseded", "superseded_by": 2})

    assert response.status_code == 200, response.text
    assert response.json()["superseded_by"] == 2
    assert client.get(f"{UTO}/adrs/2").json()["supersedes"] == [1]
    assert client.get(f"{DEFAULT}/adrs/2").json()["supersedes"] == []


def test_archived_project_accepts_no_new_adrs(client: TestClient) -> None:
    create_adr(client, UTO)
    archive(client, "uto")

    assert client.post(f"{UTO}/adrs", json=ADR).status_code == 409
    assert client.get(f"{UTO}/adrs/1").status_code == 200


def test_restored_project_accepts_content_again(client: TestClient) -> None:
    archive(client, "uto")
    client.put("/projects/uto/archive", json={"archived": False})

    assert create_adr(client, UTO)["identifier"] == "ADR-001"
    assert create_story(client, UTO, "Tarina")["title"] == "Tarina"


def test_concurrent_adrs_are_numbered_per_project(
    client: TestClient, session_factory: sessionmaker[Session]
) -> None:
    """Rinnakkain luodut ADR:t saavat kussakin projektissa yksikäsitteiset numerot (ADR-017)."""
    uto_id = uuid.UUID(client.get("/projects/uto").json()["id"])
    projects = [DEFAULT_PROJECT_ID, uto_id] * 5

    def create(project_id: uuid.UUID) -> tuple[uuid.UUID, int]:
        with session_factory() as session:
            data = AdrCreate(title="Rinnakkainen", context="K", decision="P")
            return project_id, repository.create_adr(session, project_id, data).number

    with ThreadPoolExecutor(max_workers=6) as executor:
        created = list(executor.map(create, projects))

    for project_id in (DEFAULT_PROJECT_ID, uto_id):
        numbers = sorted(number for owner, number in created if owner == project_id)
        assert numbers == [1, 2, 3, 4, 5]
