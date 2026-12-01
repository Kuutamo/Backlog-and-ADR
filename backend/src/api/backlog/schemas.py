"""Backlogin rajapinnan syöte- ja vastausmallit."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from api.backlog.models import TITLE_MAX_LENGTH, StoryStatus

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH),
    Field(description="Tarinan otsikko. Pakollinen, välilyönnit reunoilta poistetaan."),
]


class StoryCreate(BaseModel):
    """Uuden tarinan tiedot."""

    title: Title
    description: str | None = Field(default=None, description="Vapaamuotoinen kuvaus.")


class StoryUpdate(BaseModel):
    """Tarinan muutokset (B-02). Vain annetut kentät muuttuvat."""

    title: Title | None = None
    description: str | None = Field(
        default=None, description="Uusi kuvaus. Tyhjä tai null poistaa kuvauksen."
    )
    status: StoryStatus | None = Field(
        default=None,
        description="Uusi tila: backlog (Backlog), in_progress (Työn alla) tai done (Valmis).",
    )

    @field_validator("title", "status")
    @classmethod
    def not_null(cls, value: object) -> object:
        # Kentän saa jättää pois, mutta otsikkoa tai tilaa ei voi poistaa null-arvolla.
        if value is None:
            raise ValueError("Kenttä ei voi olla tyhjä")
        return value

    @field_validator("description")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class StoryRead(BaseModel):
    """Tallennettu tarina."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    status: StoryStatus
    created_at: datetime
