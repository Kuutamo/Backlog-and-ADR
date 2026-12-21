"""Backlogin tietomallit."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.db import Base

TITLE_MAX_LENGTH = 200


class StoryStatus(StrEnum):
    """Tarinan tila (B-05). Käyttöliittymän nimet: Backlog, Työn alla, Valmis."""

    BACKLOG = "backlog"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class Story(Base):
    """Käyttäjätarina."""

    __tablename__ = "stories"
    # Sama rajoite ja nimi kuin migraatiossa 0003 (ADR-007).
    __table_args__ = (
        CheckConstraint("status IN ('backlog', 'in_progress', 'done')", name="ck_stories_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[StoryStatus] = mapped_column(
        Enum(
            StoryStatus,
            native_enum=False,
            length=20,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        default=StoryStatus.BACKLOG,
        server_default=StoryStatus.BACKLOG.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
    criteria: Mapped[list["AcceptanceCriterion"]] = relationship(
        order_by="AcceptanceCriterion.position",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )

    @property
    def acceptance_criteria(self) -> list[str]:
        """Hyväksymiskriteerien tekstit järjestyksessä (B-03)."""
        return [criterion.text for criterion in self.criteria]


class AcceptanceCriterion(Base):
    """Tarinan hyväksymiskriteeri (B-03). Järjestys tallennetaan sarakkeeseen position."""

    __tablename__ = "acceptance_criteria"
    # Sama rajoite ja nimi kuin migraatiossa 0004.
    __table_args__ = (
        UniqueConstraint("story_id", "position", name="uq_acceptance_criteria_story_position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    story_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stories.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
