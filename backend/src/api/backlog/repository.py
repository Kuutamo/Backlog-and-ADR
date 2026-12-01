"""Tarinoiden tallennus ja haku."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.backlog.models import Story
from api.backlog.schemas import StoryCreate, StoryUpdate


def create_story(session: Session, data: StoryCreate) -> Story:
    story = Story(title=data.title, description=data.description)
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
    """Päivittää vain pyynnössä annetut kentät."""
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(story, field, value)
    session.commit()
    session.refresh(story)
    return story


def delete_story(session: Session, story: Story) -> None:
    session.delete(story)
    session.commit()
