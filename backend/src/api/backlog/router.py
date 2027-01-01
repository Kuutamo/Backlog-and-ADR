"""Backlogin REST-rajapinta."""

import uuid
from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from api.backlog import repository
from api.backlog.models import Story, StoryPriority, StorySort
from api.backlog.schemas import StoryCreate, StoryRead, StoryUpdate
from api.db import get_session
from api.projects.router import ARCHIVED, ActiveProjectDep, ProjectDep

router = APIRouter(prefix="/projects/{key}/stories", tags=["backlog"])

SessionDep = Annotated[Session, Depends(get_session)]

NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "Projektia tai tarinaa ei löydy"}
}
PROJECT_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Projektia ei löydy"}}


def get_story_or_404(story_id: uuid.UUID, project: ProjectDep, session: SessionDep) -> Story:
    story = repository.get_story(session, project.id, story_id)
    if story is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarinaa ei löydy")
    return story


StoryDep = Annotated[Story, Depends(get_story_or_404)]


@router.post(
    "",
    response_model=StoryRead,
    status_code=status.HTTP_201_CREATED,
    responses={**PROJECT_NOT_FOUND, **ARCHIVED},
)
def create_story(data: StoryCreate, project: ActiveProjectDep, session: SessionDep) -> Story:
    """Lisää projektiin uuden käyttäjätarinan (B-01, P-02)."""
    return repository.create_story(session, project.id, data)


@router.get("", response_model=list[StoryRead], responses=PROJECT_NOT_FOUND)
def list_stories(
    project: ProjectDep,
    session: SessionDep,
    priority: Annotated[
        list[StoryPriority] | None,
        Query(description="Näytä vain nämä prioriteetit. Parametrin voi antaa useita kertoja."),
    ] = None,
    sort: Annotated[
        StorySort,
        Query(
            description="Järjestys: priority (Must ensin, B-04) tai wsjf (suurin WSJF ensin, "
            "pisteyttämättömät viimeisenä, B-06)."
        ),
    ] = StorySort.PRIORITY,
) -> Sequence[Story]:
    """Listaa tarinat valitussa järjestyksessä, saman arvon sisällä uusin ensin.

    Oletuksena prioriteetin mukaan (Must ensin, priorisoimattomat viimeisenä, B-04).
    """
    return repository.list_stories(session, project.id, priority, sort)


@router.patch("/{story_id}", response_model=StoryRead, responses=NOT_FOUND)
def update_story(data: StoryUpdate, story: StoryDep, session: SessionDep) -> Story:
    """Muokkaa tarinan otsikkoa, kuvausta tai tilaa (B-02, B-05)."""
    return repository.update_story(session, story, data)


@router.delete("/{story_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_story(story: StoryDep, session: SessionDep) -> Response:
    """Poistaa tarinan pysyvästi (B-02). Vahvistus kysytään käyttöliittymässä."""
    repository.delete_story(session, story)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
