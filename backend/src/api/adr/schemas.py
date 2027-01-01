"""ADR-rekisterin rajapinnan syöte- ja vastausmallit."""

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    computed_field,
    field_validator,
    model_validator,
)

from api.adr.models import TAG_MAX_LENGTH, TAGS_MAX_COUNT, TITLE_MAX_LENGTH, AdrStatus

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH),
    Field(description="Päätöksen otsikko. Pakollinen."),
]
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def format_identifier(number: int) -> str:
    """Muodostaa näyttömuodon, esim. 1 -> ``ADR-001``."""
    return f"ADR-{number:03d}"


def normalize_tags(tags: list[str]) -> list[str]:
    """Pienet kirjaimet, ei tyhjiä eikä toistoja, aakkosjärjestys (ADR-015)."""
    normalized = sorted({tag.strip().lower() for tag in tags} - {""})
    if len(normalized) > TAGS_MAX_COUNT:
        raise ValueError(f"Tageja voi olla enintään {TAGS_MAX_COUNT}")
    for tag in normalized:
        if len(tag) > TAG_MAX_LENGTH:
            raise ValueError(f"Tagin enimmäispituus on {TAG_MAX_LENGTH} merkkiä")
        if "," in tag:
            raise ValueError("Tagissa ei voi olla pilkkua")
    return normalized


Tags = Annotated[
    list[str],
    AfterValidator(normalize_tags),
    Field(description="Tagit. Tallennetaan pienillä kirjaimilla ja ilman toistoja."),
]


def blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


class AdrCreate(BaseModel):
    """Uuden ADR:n tiedot. Numeroa ei anneta: palvelin antaa sen (ADR-005)."""

    title: Title
    context: RequiredText = Field(description="Miksi päätös tarvitaan. Pakollinen.")
    decision: RequiredText = Field(description="Mitä päätettiin. Pakollinen.")
    alternatives: str | None = Field(default=None, description="Harkitut vaihtoehdot.")
    consequences: str | None = Field(default=None, description="Päätöksen seuraukset.")
    tags: Tags = []

    @field_validator("alternatives", "consequences")
    @classmethod
    def optional_text(cls, value: str | None) -> str | None:
        return blank_to_none(value)


class AdrUpdate(BaseModel):
    """ADR:n sisällön muutokset. Vain annetut kentät muuttuvat.

    Sallittu vain ehdotetulle ADR:lle (ADR-007). Numeroa ja tilaa ei muuteta tällä.
    """

    title: Title | None = None
    context: RequiredText | None = Field(default=None, description="Konteksti.")
    decision: RequiredText | None = Field(default=None, description="Päätös.")
    alternatives: str | None = Field(
        default=None, description="Vaihtoehdot. Tyhjä tai null poistaa."
    )
    consequences: str | None = Field(
        default=None, description="Seuraukset. Tyhjä tai null poistaa."
    )

    @field_validator("title", "context", "decision")
    @classmethod
    def not_null(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Pakollista kenttää ei voi tyhjentää")
        return value

    @field_validator("alternatives", "consequences")
    @classmethod
    def optional_text(cls, value: str | None) -> str | None:
        return blank_to_none(value)


class AdrTagsChange(BaseModel):
    """Tagien vaihto (A-04). Korvaa kaikki tagit, sallittu kaikissa tiloissa."""

    tags: Tags


class AdrStatusChange(BaseModel):
    """Tilan vaihto (A-02)."""

    status: AdrStatus = Field(
        description="Uusi tila: proposed (Ehdotettu), accepted (Hyväksytty), "
        "rejected (Hylätty) tai superseded (Korvattu)."
    )
    superseded_by: int | None = Field(
        default=None,
        description="Korvaavan ADR:n numero. Pakollinen tilassa superseded, muuten ei sallittu.",
    )

    @model_validator(mode="after")
    def superseded_by_matches_status(self) -> Self:
        if self.status is AdrStatus.SUPERSEDED and self.superseded_by is None:
            raise ValueError("Korvatulle ADR:lle on annettava korvaavan ADR:n numero")
        if self.status is not AdrStatus.SUPERSEDED and self.superseded_by is not None:
            raise ValueError("Korvaavan ADR:n voi antaa vain tilassa superseded")
        return self


class AdrRead(BaseModel):
    """Tallennettu ADR."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID = Field(description="Projekti, johon ADR kuuluu (P-02).")
    number: int = Field(description="Juokseva numero projektin sisällä (ADR-017).")
    title: str
    context: str
    decision: str
    alternatives: str | None
    consequences: str | None
    tags: list[str]
    status: AdrStatus
    status_changed_at: datetime
    superseded_by: int | None = Field(description="Tämän ADR:n korvaavan ADR:n numero.")
    supersedes: list[int] = Field(description="Numerot ADR:istä, jotka tämä ADR korvaa.")
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def identifier(self) -> str:
        """Näyttömuoto, esim. ``ADR-001``."""
        return format_identifier(self.number)
