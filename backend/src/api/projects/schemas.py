"""Projektien rajapinnan syöte- ja vastausmallit."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from api.projects.models import KEY_MAX_LENGTH, KEY_PATTERN, NAME_MAX_LENGTH, RESERVED_KEYS

Key = Annotated[
    str,
    StringConstraints(max_length=KEY_MAX_LENGTH, pattern=KEY_PATTERN),
    Field(
        description="Yksilöivä tunniste osoitteissa, esim. uto. Pienet kirjaimet, numerot ja "
        "väliviivat. Ei muutu luonnin jälkeen."
    ),
]
Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=NAME_MAX_LENGTH),
    Field(description="Projektin nimi. Pakollinen, välilyönnit reunoilta poistetaan."),
]


def blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


class ProjectCreate(BaseModel):
    """Uuden projektin tiedot."""

    key: Key
    name: Name
    description: str | None = Field(default=None, description="Vapaamuotoinen kuvaus.")

    @field_validator("key")
    @classmethod
    def not_reserved(cls, value: str) -> str:
        if value in RESERVED_KEYS:
            raise ValueError(f"Tunniste {value} on varattu sovelluksen omille poluille")
        return value

    @field_validator("description")
    @classmethod
    def optional_text(cls, value: str | None) -> str | None:
        return blank_to_none(value)


class ProjectUpdate(BaseModel):
    """Projektin muutokset. Vain annetut kentät muuttuvat. Tunnistetta ei voi muuttaa."""

    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    description: str | None = Field(
        default=None, description="Uusi kuvaus. Tyhjä tai null poistaa kuvauksen."
    )

    @field_validator("name")
    @classmethod
    def not_null(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Nimi ei voi olla tyhjä")
        return value

    @field_validator("description")
    @classmethod
    def optional_text(cls, value: str | None) -> str | None:
        return blank_to_none(value)


class ProjectArchive(BaseModel):
    """Arkistointi tai palautus (ADR-017)."""

    archived: bool = Field(description="true arkistoi projektin, false palauttaa sen.")


class ProjectRead(BaseModel):
    """Tallennettu projekti."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    key: str
    name: str
    description: str | None
    archived: bool
    archived_at: datetime | None
    created_at: datetime
