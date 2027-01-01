"""Projektien tietomalli."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from api.db import Base

KEY_MAX_LENGTH = 50
NAME_MAX_LENGTH = 200
# Tunniste: pienet kirjaimet ja numerot, osat erotettu yhdellä väliviivalla (esim. backlog-and-adr).
KEY_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"

# Käyttöliittymän osoite on /{tunniste}, joten palvelimen omia polkuja ei voi käyttää (P-03).
RESERVED_KEYS = frozenset({"api", "assets"})

# Migraation 0008 luoma projekti, johon aiemmat tarinat ja ADR:t kuuluvat (ADR-017).
DEFAULT_PROJECT_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
DEFAULT_PROJECT_KEY = "backlog-and-adr"


class Project(Base):
    """Projekti. Projekteja ei poisteta vaan ne arkistoidaan (ADR-017)."""

    __tablename__ = "projects"
    # Sama rajoite ja nimi kuin migraatiossa 0008.
    __table_args__ = (CheckConstraint(f"key ~ '{KEY_PATTERN}'", name="ck_projects_key"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    key: Mapped[str] = mapped_column(String(KEY_MAX_LENGTH), unique=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )

    @property
    def archived(self) -> bool:
        return self.archived_at is not None
