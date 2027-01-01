"""P-01: Tuoteomistajana voin lisätä projekteja ja arkistoida ne.

Hyväksymiskriteerit: projektilla on nimi, yksilöivä tunniste ja vapaaehtoinen kuvaus, nimeä ja
kuvausta voi muokata, projektin voi arkistoida ja palauttaa mutta ei poistaa, arkistoidut eivät
näy oletuslistassa, ja projekti Backlog-and-ADR on valmiina (ADR-017).
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

UTO: dict[str, Any] = {"key": "uto", "name": "Uto", "description": "JRPG."}


def create_project(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post("/projects", json={**UTO, **overrides})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def keys(client: TestClient, query: str = "") -> list[str]:
    response = client.get(f"/projects{query}")
    assert response.status_code == 200, response.text
    return [project["key"] for project in response.json()]


def test_default_project_exists(client: TestClient) -> None:
    response = client.get("/projects/backlog-and-adr")

    assert response.status_code == 200
    assert response.json()["name"] == "Backlog-and-ADR"
    assert response.json()["archived"] is False


def test_create_project_with_key_name_and_description(client: TestClient) -> None:
    project = create_project(client)

    assert project["key"] == "uto"
    assert project["name"] == "Uto"
    assert project["description"] == "JRPG."
    assert project["archived"] is False
    assert project["archived_at"] is None
    assert project["id"]
    assert project["created_at"]


def test_description_is_optional_and_blank_becomes_empty(client: TestClient) -> None:
    assert create_project(client, key="a", description=None)["description"] is None
    assert create_project(client, key="b", description="   ")["description"] is None


def test_name_is_trimmed_and_required(client: TestClient) -> None:
    assert create_project(client, name="  Uto  ")["name"] == "Uto"
    response = client.post("/projects", json={**UTO, "key": "tyhja", "name": "   "})
    assert response.status_code == 422


@pytest.mark.parametrize(
    "key", ["Uto", "uto peli", "-uto", "uto-", "uto--peli", "ä", "", "a" * 51, "uto_peli"]
)
def test_key_must_be_lowercase_letters_digits_and_hyphens(client: TestClient, key: str) -> None:
    response = client.post("/projects", json={**UTO, "key": key})

    assert response.status_code == 422


@pytest.mark.parametrize("key", ["uto", "uto-2", "backlog-and-adr-2", "a" * 50])
def test_valid_keys_are_accepted(client: TestClient, key: str) -> None:
    assert create_project(client, key=key)["key"] == key


def test_key_must_be_unique(client: TestClient) -> None:
    create_project(client)

    response = client.post("/projects", json={**UTO, "name": "Toinen Uto"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Projektin tunniste uto on jo käytössä"


def test_default_project_key_is_reserved(client: TestClient) -> None:
    response = client.post("/projects", json={**UTO, "key": "backlog-and-adr"})

    assert response.status_code == 409


def test_get_project_by_key(client: TestClient) -> None:
    create_project(client)

    response = client.get("/projects/uto")

    assert response.status_code == 200
    assert response.json()["name"] == "Uto"


def test_unknown_project_is_not_found(client: TestClient) -> None:
    assert client.get("/projects/ei-ole").status_code == 404
    assert client.patch("/projects/ei-ole", json={"name": "X"}).status_code == 404
    assert client.put("/projects/ei-ole/archive", json={"archived": True}).status_code == 404


def test_name_and_description_can_be_changed(client: TestClient) -> None:
    create_project(client)

    response = client.patch("/projects/uto", json={"name": "Uto-saaga", "description": "Peli."})

    assert response.status_code == 200
    assert response.json()["name"] == "Uto-saaga"
    assert response.json()["description"] == "Peli."
    assert client.get("/projects/uto").json()["name"] == "Uto-saaga"


def test_update_keeps_fields_not_given_and_clears_description_with_null(
    client: TestClient,
) -> None:
    create_project(client)

    renamed = client.patch("/projects/uto", json={"name": "Uusi"}).json()
    cleared = client.patch("/projects/uto", json={"description": None}).json()

    assert renamed["description"] == "JRPG."
    assert cleared["name"] == "Uusi"
    assert cleared["description"] is None


def test_key_cannot_be_changed(client: TestClient) -> None:
    """Tunniste on osoitteissa ja viitteissä, joten se pysyy samana (ADR-017)."""
    create_project(client)

    response = client.patch("/projects/uto", json={"key": "uto2"})

    assert response.status_code == 422
    assert client.get("/projects/uto").status_code == 200


def test_name_cannot_be_cleared(client: TestClient) -> None:
    create_project(client)

    assert client.patch("/projects/uto", json={"name": None}).status_code == 422
    assert client.patch("/projects/uto", json={"name": " "}).status_code == 422


def test_project_can_be_archived_and_restored(client: TestClient) -> None:
    create_project(client)

    archived = client.put("/projects/uto/archive", json={"archived": True})
    assert archived.status_code == 200
    assert archived.json()["archived"] is True
    assert archived.json()["archived_at"]

    restored = client.put("/projects/uto/archive", json={"archived": False})
    assert restored.status_code == 200
    assert restored.json()["archived"] is False
    assert restored.json()["archived_at"] is None


def test_archiving_twice_keeps_original_archive_time(client: TestClient) -> None:
    create_project(client)
    first = client.put("/projects/uto/archive", json={"archived": True}).json()

    second = client.put("/projects/uto/archive", json={"archived": True}).json()

    assert second["archived_at"] == first["archived_at"]


def test_archived_projects_are_hidden_by_default_but_can_be_listed(client: TestClient) -> None:
    create_project(client)
    create_project(client, key="vanha", name="Vanha")
    client.put("/projects/vanha/archive", json={"archived": True})

    assert keys(client) == ["backlog-and-adr", "uto"]
    assert keys(client, "?include_archived=true") == ["backlog-and-adr", "uto", "vanha"]


def test_archived_project_can_still_be_read_and_renamed(client: TestClient) -> None:
    create_project(client)
    client.put("/projects/uto/archive", json={"archived": True})

    assert client.get("/projects/uto").json()["archived"] is True
    assert client.patch("/projects/uto", json={"name": "Uto (arkisto)"}).status_code == 200


def test_list_is_ordered_by_name_ignoring_case(client: TestClient) -> None:
    create_project(client, key="c", name="cebu")
    create_project(client, key="a", name="Alfa")
    create_project(client, key="z", name="Zeta")

    assert keys(client) == ["a", "backlog-and-adr", "c", "z"]


def test_projects_cannot_be_deleted(client: TestClient) -> None:
    create_project(client)

    assert client.delete("/projects/uto").status_code == 405
    assert client.get("/projects/uto").status_code == 200


@pytest.mark.parametrize("key", ["api", "assets"])
def test_key_reserved_for_app_paths_is_rejected(client: TestClient, key: str) -> None:
    """Tunniste on käyttöliittymän osoitteessa (/uto), joten palvelimen polut ovat varattuja."""
    response = client.post("/projects", json={**UTO, "key": key})

    assert response.status_code == 422
    assert "varattu" in response.text
