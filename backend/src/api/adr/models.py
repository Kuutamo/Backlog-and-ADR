"""ADR-rekisterin tietomallit."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from api.db import Base

TITLE_MAX_LENGTH = 200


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

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    number: Mapped[int] = mapped_column(Integer, unique=True)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH))
    context: Mapped[str] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(Text)
    alternatives: Mapped[str | None] = mapped_column(Text)
    consequences: Mapped[str | None] = mapped_column(Text)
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
    superseded_by: Mapped[int | None] = mapped_column(ForeignKey("adrs.number"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
