"""Projektien REST-rajapinta (P-01, ADR-017)."""

from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.db import get_session
from api.projects import repository
from api.projects.models import Project
from api.projects.schemas import ProjectArchive, ProjectCreate, ProjectRead, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])

SessionDep = Annotated[Session, Depends(get_session)]

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Projektia ei löydy"}}
CONFLICT: dict[int | str, dict[str, Any]] = {409: {"description": "Tunniste on jo käytössä"}}


def get_project_or_404(key: str, session: SessionDep) -> Project:
    project = repository.get_project(session, key)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projektia ei löydy")
    return project


ProjectDep = Annotated[Project, Depends(get_project_or_404)]

ARCHIVED: dict[int | str, dict[str, Any]] = {
    409: {"description": "Projekti on arkistoitu, joten siihen ei voi lisätä sisältöä"}
}


def get_active_project(project: ProjectDep) -> Project:
    """Projekti, johon voi lisätä sisältöä. Arkistoitu projekti on vain luettavissa (ADR-017)."""
    if project.archived:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Arkistoituun projektiin ei voi lisätä sisältöä",
        )
    return project


ActiveProjectDep = Annotated[Project, Depends(get_active_project)]


@router.post(
    "", response_model=ProjectRead, status_code=status.HTTP_201_CREATED, responses=CONFLICT
)
def create_project(data: ProjectCreate, session: SessionDep) -> Project:
    """Luo projektin. Tunniste on yksilöivä eikä muutu luonnin jälkeen."""
    try:
        return repository.create_project(session, data)
    except repository.DuplicateKeyError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Projektin tunniste {data.key} on jo käytössä",
        ) from error


@router.get("", response_model=list[ProjectRead])
def list_projects(
    session: SessionDep,
    include_archived: Annotated[
        bool, Query(description="Näytä myös arkistoidut projektit.")
    ] = False,
) -> Sequence[Project]:
    """Listaa projektit nimen mukaan. Arkistoidut vain pyydettäessä."""
    return repository.list_projects(session, include_archived=include_archived)


@router.get("/{key}", response_model=ProjectRead, responses=NOT_FOUND)
def get_project(project: ProjectDep) -> Project:
    return project


@router.patch("/{key}", response_model=ProjectRead, responses=NOT_FOUND)
def update_project(data: ProjectUpdate, project: ProjectDep, session: SessionDep) -> Project:
    """Muuttaa nimeä tai kuvausta. Myös arkistoitua projektia voi muokata."""
    return repository.update_project(session, project, data)


@router.put("/{key}/archive", response_model=ProjectRead, responses=NOT_FOUND)
def set_archived(change: ProjectArchive, project: ProjectDep, session: SessionDep) -> Project:
    """Arkistoi tai palauttaa projektin. Projekteja ei poisteta (ADR-017)."""
    return repository.set_archived(session, project, change.archived)
