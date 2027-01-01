"""Tarinoiden tallennus ja haku."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import ColumnElement, Float, case, cast, select
from sqlalchemy.orm import Session

from api.backlog.models import (
    PRIORITY_ORDER,
    AcceptanceCriterion,
    Story,
    StoryPriority,
    StorySort,
)
from api.backlog.schemas import StoryCreate, StoryUpdate


def create_story(session: Session, project_id: uuid.UUID, data: StoryCreate) -> Story:
    story = Story(
        project_id=project_id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        business_value=data.business_value,
        time_criticality=data.time_criticality,
        risk_reduction=data.risk_reduction,
        job_size=data.job_size,
    )
    _set_criteria(story, data.acceptance_criteria)
    session.add(story)
    session.commit()
    session.refresh(story)
    return story


def list_stories(
    session: Session,
    project_id: uuid.UUID,
    priorities: Sequence[StoryPriority] | None = None,
    sort: StorySort = StorySort.PRIORITY,
) -> Sequence[Story]:
    """Palauttaa tarinat valitussa järjestyksessä ja saman arvon sisällä uusimman ensin.

    Prioriteettijärjestyksessä priorisoimattomat tulevat viimeisenä (B-04), WSJF-järjestyksessä
    suurin WSJF ensin ja pisteyttämättömät viimeisenä (B-06). Jos prioriteetteja annetaan, vain ne
    palautetaan.
    """
    order: ColumnElement[Any]
    if sort is StorySort.WSJF:
        # Sama kaava kuin Story.wsjf. NULL-osatekijä tekee koko lausekkeesta NULL:n.
        wsjf = (
            cast(Story.business_value + Story.time_criticality + Story.risk_reduction, Float)
            / Story.job_size
        )
        order = wsjf.desc().nulls_last()
    else:
        order = case(
            {priority: index for index, priority in enumerate(PRIORITY_ORDER)},
            value=Story.priority,
            else_=len(PRIORITY_ORDER),
        )
    query = (
        select(Story).where(Story.project_id == project_id).order_by(order, Story.created_at.desc())
    )
    if priorities:
        query = query.where(Story.priority.in_(priorities))
    return session.scalars(query).all()


def get_story(session: Session, project_id: uuid.UUID, story_id: uuid.UUID) -> Story | None:
    """Tarina vain, jos se kuuluu annettuun projektiin (ADR-017)."""
    story = session.get(Story, story_id)
    return story if story is not None and story.project_id == project_id else None


def update_story(session: Session, story: Story, data: StoryUpdate) -> Story:
    """Päivittää vain pyynnössä annetut kentät. Annetut kriteerit korvaavat aiemmat."""
    changes = data.model_dump(exclude_unset=True)
    criteria = changes.pop("acceptance_criteria", None)
    for field, value in changes.items():
        setattr(story, field, value)
    if criteria is not None:
        story.criteria.clear()
        # Vanhat rivit poistetaan ennen uusia, jotta järjestysnumeron yksilöivyys ei törmää.
        session.flush()
        _set_criteria(story, criteria)
    session.commit()
    session.refresh(story)
    return story


def delete_story(session: Session, story: Story) -> None:
    session.delete(story)
    session.commit()


def _set_criteria(story: Story, texts: list[str]) -> None:
    story.criteria = [
        AcceptanceCriterion(position=position, text=text) for position, text in enumerate(texts)
    ]
