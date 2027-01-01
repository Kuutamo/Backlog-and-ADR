"""ADR:ien tallennus ja haku."""

import uuid
from collections.abc import Sequence

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from api.adr.lifecycle import STATUS_LABELS, can_edit, can_transition
from api.adr.models import Adr, AdrStatus
from api.adr.schemas import AdrCreate, AdrStatusChange, AdrTagsChange, AdrUpdate, format_identifier

# Transaktiokohtaisen lukon avain ADR-numeroinnille (ADR-005). Mielivaltainen,
# mutta pysyvä: sama luku kaikissa prosesseissa. Toinen avain on projektista johdettu, joten
# eri projektien numerointi ei odota toisiaan (ADR-017).
ADR_NUMBERING_LOCK = 1_001

SEARCHED_COLUMNS = (Adr.title, Adr.context, Adr.decision, Adr.alternatives, Adr.consequences)


class AdrConflictError(Exception):
    """Pyyntö ei sovi ADR:n nykyiseen tilaan (HTTP 409)."""


class InvalidReplacementError(Exception):
    """Korvaavaksi annettu ADR ei kelpaa (HTTP 422)."""


def create_adr(session: Session, project_id: uuid.UUID, data: AdrCreate) -> Adr:
    """Tallentaa ADR:n projektin seuraavalla vapaalla numerolla (edellinen suurin + 1).

    Lukko pitää numeroinnin yksikäsitteisenä myös rinnakkaisissa pyynnöissä, ja se
    vapautuu automaattisesti transaktion päättyessä. Jokaisella projektilla on oma sarja
    (ADR-017).
    """
    session.execute(
        text("SELECT pg_advisory_xact_lock(:key, hashtext(:project))"),
        {"key": ADR_NUMBERING_LOCK, "project": str(project_id)},
    )
    next_number = session.scalar(
        select(func.coalesce(func.max(Adr.number), 0) + 1).where(Adr.project_id == project_id)
    )
    # Luonti on myös ensimmäinen tilamuutos (Ehdotettu), joten aikaleimat ovat samat.
    now = session.scalar(select(func.clock_timestamp()))
    adr = Adr(
        project_id=project_id,
        number=next_number,
        created_at=now,
        status_changed_at=now,
        **data.model_dump(),
    )
    session.add(adr)
    session.commit()
    session.refresh(adr)
    return adr


def list_adrs(
    session: Session,
    project_id: uuid.UUID,
    *,
    search: str = "",
    statuses: Sequence[AdrStatus] = (),
    tags: Sequence[str] = (),
) -> Sequence[Adr]:
    """Palauttaa ehtoihin sopivat ADR:t numerojärjestyksessä (A-04).

    Jokaisen hakusanan on löydyttävä jostakin sisältökentästä, ja ADR:llä on oltava kaikki
    annetut tagit.
    """
    query = select(Adr).where(Adr.project_id == project_id).order_by(Adr.number)
    for word in search.split():
        query = query.where(
            or_(*(column.icontains(word, autoescape=True) for column in SEARCHED_COLUMNS))
        )
    if statuses:
        query = query.where(Adr.status.in_(statuses))
    if tags:
        query = query.where(Adr.tags.contains(list(tags)))
    return session.scalars(query).all()


def get_adr(
    session: Session, project_id: uuid.UUID, number: int, *, for_update: bool = False
) -> Adr | None:
    query = select(Adr).where(Adr.project_id == project_id, Adr.number == number)
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def update_adr(session: Session, adr: Adr, data: AdrUpdate) -> Adr:
    """Päivittää ehdotetun ADR:n sisällön. Muissa tiloissa muokkaus on estetty (ADR-007)."""
    if not can_edit(adr.status):
        session.rollback()
        raise AdrConflictError(
            f"Vain ehdotettua ADR:ää voi muokata. {format_identifier(adr.number)} on tilassa "
            f"{STATUS_LABELS[adr.status]}; muuta päätöstä korvaamalla se uudella ADR:llä."
        )
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(adr, field, value)
    session.commit()
    session.refresh(adr)
    return adr


def change_tags(session: Session, adr: Adr, change: AdrTagsChange) -> Adr:
    """Vaihtaa tagit. Sallittu kaikissa tiloissa, koska tagit eivät ole osa päätöstä (ADR-015)."""
    adr.tags = change.tags
    session.commit()
    session.refresh(adr)
    return adr


def change_status(session: Session, adr: Adr, change: AdrStatusChange) -> Adr:
    """Vaihtaa tilan ja tallentaa vaihtohetken (A-02)."""
    if not can_transition(adr.status, change.status):
        session.rollback()
        raise AdrConflictError(
            f"Tilaa ei voi vaihtaa: {STATUS_LABELS[adr.status]} → "
            f"{STATUS_LABELS[change.status]} ei ole sallittu."
        )
    if change.status is AdrStatus.SUPERSEDED:
        _check_replacement(session, adr, change.superseded_by)
    adr.status = change.status
    adr.superseded_by = change.superseded_by
    adr.status_changed_at = func.clock_timestamp()
    session.commit()
    session.refresh(adr)
    return adr


def _check_replacement(session: Session, adr: Adr, replacement_number: int | None) -> None:
    if replacement_number == adr.number:
        session.rollback()
        raise InvalidReplacementError("ADR ei voi korvata itseään.")
    # Korvaava rivi lukitaan, jotta rinnakkainen tilanvaihto ei ohita sääntöjä (ADR-007).
    replacement = (
        get_adr(session, adr.project_id, replacement_number, for_update=True)
        if replacement_number
        else None
    )
    if replacement is None or replacement.status is not AdrStatus.ACCEPTED:
        session.rollback()
        raise InvalidReplacementError("Korvaavan ADR:n on oltava olemassa ja hyväksytty.")
