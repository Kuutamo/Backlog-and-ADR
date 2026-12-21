"""ADR-rekisterin tietomallit."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.db import Base

TITLE_MAX_LENGTH = 200
TAG_MAX_LENGTH = 50
TAGS_MAX_COUNT = 20


class AdrStatus(StrEnum):
    """ADR:n tila (A-02, ADR-007).

    Käyttöliittymän nimet: Ehdotettu, Hyväksytty, Hylätty, Korvattu.
    """

    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class Adr(Base):
    """Arkkitehtuuripäätös (Architecture Decision Record)."""

    __tablename__ = "adrs"
    # Samat rajoitteet ja nimet kuin migraatiossa 0003 (ADR-007).
    __table_args__ = (
        CheckConstraint(
            "status IN ('proposed', 'accepted', 'rejected', 'superseded')", name="ck_adrs_status"
        ),
        CheckConstraint(
            "(status = 'superseded') = (superseded_by IS NOT NULL)", name="ck_adrs_superseded_by"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    number: Mapped[int] = mapped_column(Integer, unique=True)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    context: Mapped[str] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(Text)
    alternatives: Mapped[str | None] = mapped_column(Text)
    consequences: Mapped[str | None] = mapped_column(Text)
    # Pienillä kirjaimilla, aakkosjärjestyksessä ja ilman toistoja (ADR-015).
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list, server_default="{}")
    status: Mapped[AdrStatus] = mapped_column(
        Enum(
            AdrStatus,
            native_enum=False,
            length=20,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        default=AdrStatus.PROPOSED,
        server_default=AdrStatus.PROPOSED.value,
    )
    status_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
    superseded_by: Mapped[int | None] = mapped_column(
        ForeignKey("adrs.number", name="fk_adrs_superseded_by")
    )
    # Korvauslinkin toinen suunta luetaan samasta viiteavaimesta, joten suunnat eivät voi
    # olla ristiriidassa (A-03).
    superseded_adrs: Mapped[list["Adr"]] = relationship(
        lazy="selectin", order_by=lambda: Adr.number, viewonly=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )

    @property
    def supersedes(self) -> list[int]:
        """Numerot ADR:istä, jotka tämä ADR korvaa (A-03)."""
        return [adr.number for adr in self.superseded_adrs]
