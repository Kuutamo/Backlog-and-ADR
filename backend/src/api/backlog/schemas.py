"""Backlogin rajapinnan syöte- ja vastausmallit."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    field_validator,
)

from api.backlog.models import TITLE_MAX_LENGTH, WSJF_SCALE, StoryPriority, StoryStatus

Title = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=TITLE_MAX_LENGTH),
    Field(description="Tarinan otsikko. Pakollinen, välilyönnit reunoilta poistetaan."),
]


PRIORITY_DESCRIPTION = (
    "Prioriteetti MoSCoW-asteikolla (B-04): must, should, could tai wont. "
    "null tarkoittaa, ettei tarinaa ole priorisoitu."
)


SCALE_TEXT = ", ".join(str(value) for value in WSJF_SCALE)


def in_wsjf_scale(value: int) -> int:
    if value not in WSJF_SCALE:
        raise ValueError(f"Arvon pitää olla jokin seuraavista: {SCALE_TEXT}")
    return value


WsjfScore = Annotated[StrictInt, AfterValidator(in_wsjf_scale)]


def wsjf_field(description: str) -> Any:
    return Field(
        default=None,
        description=f"{description} (B-06). Muokattu Fibonacci: {SCALE_TEXT}. "
        "null tarkoittaa, ettei arvoa ole annettu.",
    )


class WsjfScores(BaseModel):
    """WSJF:n osatekijät (B-06). Kaikki ovat vapaaehtoisia."""

    business_value: WsjfScore | None = wsjf_field("Liiketoiminta-arvo")
    time_criticality: WsjfScore | None = wsjf_field("Aikakriittisyys")
    risk_reduction: WsjfScore | None = wsjf_field("Riskin pieneneminen tai mahdollisuus")
    job_size: WsjfScore | None = wsjf_field("Työmäärä")


def clean_criteria(values: list[str]) -> list[str]:
    """Poistaa välilyönnit reunoilta ja ohittaa tyhjät kriteerit (B-03)."""
    return [stripped for value in values if (stripped := value.strip())]


class StoryCreate(WsjfScores):
    """Uuden tarinan tiedot."""

    title: Title
    description: str | None = Field(default=None, description="Vapaamuotoinen kuvaus.")
    priority: StoryPriority | None = Field(default=None, description=PRIORITY_DESCRIPTION)
    acceptance_criteria: list[str] = Field(
        default_factory=list,
        description="Hyväksymiskriteerit järjestyksessä. Tyhjät rivit ohitetaan.",
    )

    @field_validator("acceptance_criteria")
    @classmethod
    def criteria(cls, values: list[str]) -> list[str]:
        return clean_criteria(values)


class StoryUpdate(WsjfScores):
    """Tarinan muutokset (B-02). Vain annetut kentät muuttuvat.

    WSJF-pisteen voi tyhjentää null-arvolla (B-06).
    """

    title: Title | None = None
    description: str | None = Field(
        default=None, description="Uusi kuvaus. Tyhjä tai null poistaa kuvauksen."
    )
    status: StoryStatus | None = Field(
        default=None,
        description="Uusi tila: backlog (Backlog), in_progress (Työn alla) tai done (Valmis).",
    )

    priority: StoryPriority | None = Field(default=None, description=PRIORITY_DESCRIPTION)
    acceptance_criteria: list[str] | None = Field(
        default=None,
        description="Hyväksymiskriteerit järjestyksessä (B-03). Korvaa aiemmat kokonaan; "
        "tyhjä lista poistaa kaikki. Tyhjät rivit ohitetaan.",
    )

    @field_validator("title", "status", "acceptance_criteria")
    @classmethod
    def not_null(cls, value: object) -> object:
        # Kentän saa jättää pois, mutta otsikkoa, tilaa tai kriteerejä ei voi antaa null-arvona.
        if value is None:
            raise ValueError("Kenttä ei voi olla tyhjä")
        return value

    @field_validator("description")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("acceptance_criteria")
    @classmethod
    def criteria(cls, values: list[str] | None) -> list[str] | None:
        return None if values is None else clean_criteria(values)


class StoryRead(BaseModel):
    """Tallennettu tarina."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID = Field(description="Projekti, johon tarina kuuluu (P-02).")
    title: str
    description: str | None
    status: StoryStatus
    priority: StoryPriority | None
    acceptance_criteria: list[str]
    business_value: int | None
    time_criticality: int | None
    risk_reduction: int | None
    job_size: int | None
    wsjf: float | None = Field(
        description="(Arvo + aikakriittisyys + riskin pieneneminen) / työmäärä kahden desimaalin "
        "tarkkuudella. null, jos jokin osatekijä puuttuu (B-06)."
    )
    created_at: datetime
