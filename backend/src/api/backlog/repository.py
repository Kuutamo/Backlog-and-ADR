"""Tarinoiden tallennus ja haku."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.backlog.models import AcceptanceCriterion, Story
from api.backlog.schemas import StoryCreate, StoryUpdate


def create_story(session: Session, data: StoryCreate) -> Story:
    story = Story(title=data.title, description=data.description)
    _set_criteria(story, data.acceptance_criteria)
    session.add(story)
    session.commit()
    session.refresh(story)
    return story


def list_stories(session: Session) -> Sequence[Story]:
    """Palauttaa tarinat uusimmasta vanhimpaan."""
    return session.scalars(select(Story).order_by(Story.created_at.desc())).all()


def get_story(session: Session, story_id: uuid.UUID) -> Story | None:
    return session.get(Story, story_id)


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
