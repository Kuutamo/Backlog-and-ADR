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
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.db import Base
from api.projects.models import DEFAULT_PROJECT_ID

TITLE_MAX_LENGTH = 200


class StoryStatus(StrEnum):
    """Tarinan tila (B-05). Käyttöliittymän nimet: Backlog, Työn alla, Valmis."""

    BACKLOG = "backlog"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class StoryPriority(StrEnum):
    """Tarinan prioriteetti MoSCoW-asteikolla (B-04). Tyhjä arvo tarkoittaa "Ei priorisoitu"."""

    MUST = "must"
    SHOULD = "should"
    COULD = "could"
    WONT = "wont"


# Listan järjestys: Must ensin, priorisoimattomat viimeisenä (B-04).
PRIORITY_ORDER: tuple[StoryPriority, ...] = tuple(StoryPriority)

# WSJF-pisteiden sallitut arvot: muokattu Fibonacci (B-06, ADR-016).
WSJF_SCALE: tuple[int, ...] = (1, 2, 3, 5, 8, 13, 20)
WSJF_FIELDS: tuple[str, ...] = ("business_value", "time_criticality", "risk_reduction", "job_size")
_SCALE_SQL = ", ".join(str(value) for value in WSJF_SCALE)


class StorySort(StrEnum):
    """Tarinalistan järjestys: prioriteetti (B-04) tai WSJF (B-06)."""

    PRIORITY = "priority"
    WSJF = "wsjf"


class Story(Base):
    """Käyttäjätarina."""

    __tablename__ = "stories"
    # Sama rajoite ja nimi kuin migraatiossa 0003 (ADR-007).
    __table_args__ = (
        CheckConstraint("status IN ('backlog', 'in_progress', 'done')", name="ck_stories_status"),
        # Sama rajoite ja nimi kuin migraatiossa 0005 (B-04).
        CheckConstraint(
            "priority IN ('must', 'should', 'could', 'wont')", name="ck_stories_priority"
        ),
        # Samat rajoitteet ja nimet kuin migraatiossa 0007 (B-06).
        *(
            CheckConstraint(f"{field} IN ({_SCALE_SQL})", name=f"ck_stories_{field}")
            for field in WSJF_FIELDS
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    # Projekti, johon tarina kuuluu (P-02, ADR-017). Oletusarvo on edellisen version tallennuksia
    # varten (migraatio 0009).
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", name="fk_stories_project"),
        index=True,
        server_default=text(f"'{DEFAULT_PROJECT_ID}'::uuid"),
    )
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
    priority: Mapped[StoryPriority | None] = mapped_column(
        Enum(
            StoryPriority,
            native_enum=False,
            length=10,
            values_callable=lambda priorities: [priority.value for priority in priorities],
        ),
        default=None,
    )
    # WSJF-pisteet (B-06). Tyhjä arvo tarkoittaa, ettei osatekijää ole vielä arvioitu.
    business_value: Mapped[int | None] = mapped_column(SmallInteger)
    time_criticality: Mapped[int | None] = mapped_column(SmallInteger)
    risk_reduction: Mapped[int | None] = mapped_column(SmallInteger)
    job_size: Mapped[int | None] = mapped_column(SmallInteger)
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

    @property
    def wsjf(self) -> float | None:
        """(Arvo + aikakriittisyys + riskin pieneneminen) / työmäärä kahden desimaalin tarkkuudella.

        Tyhjä, jos jokin osatekijä puuttuu (B-06).
        """
        if (
            self.business_value is None
            or self.time_criticality is None
            or self.risk_reduction is None
            or self.job_size is None
        ):
            return None
        cost_of_delay = self.business_value + self.time_criticality + self.risk_reduction
        return round(cost_of_delay / self.job_size, 2)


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
