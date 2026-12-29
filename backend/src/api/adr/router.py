"""ADR-rekisterin REST-rajapinta."""

from collections.abc import Sequence
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from api.adr import repository
from api.adr.models import Adr, AdrStatus
from api.adr.schemas import AdrCreate, AdrRead, AdrStatusChange, AdrTagsChange, AdrUpdate, Tags
from api.db import get_session

router = APIRouter(prefix="/adrs", tags=["adr"])

SessionDep = Annotated[Session, Depends(get_session)]

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Ei löydy"}}
CONFLICT: dict[int | str, dict[str, Any]] = {
    409: {"description": "Ei sallittu ADR:n nykyisessä tilassa"}
}


def _get_or_404(session: Session, number: int, *, for_update: bool = False) -> Adr:
    adr = repository.get_adr(session, number, for_update=for_update)
    if adr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ADR:ää ei löydy")
    return adr


@router.post("", response_model=AdrRead, status_code=status.HTTP_201_CREATED)
def create_adr(data: AdrCreate, session: SessionDep) -> Adr:
    """Luo ADR:n vakiopohjalla ja antaa sille seuraavan numeron (A-01)."""
    return repository.create_adr(session, data)


@router.get("", response_model=list[AdrRead])
def list_adrs(
    session: SessionDep,
    q: Annotated[
        str,
        Query(
            max_length=200,
            description="Hakusanat. Jokaisen on löydyttävä otsikosta tai sisällöstä.",
        ),
    ] = "",
    statuses: Annotated[
        list[AdrStatus] | None,
        Query(
            alias="status",
            description="Näytä vain nämä tilat. Parametrin voi antaa useita kertoja.",
        ),
    ] = None,
    tags: Annotated[
        Tags | None,
        Query(alias="tag", description="Näytä vain ADR:t, joilla on kaikki nämä tagit."),
    ] = None,
) -> Sequence[Adr]:
    """Listaa ADR:t numerojärjestyksessä. Hakuehdot yhdistetään (A-04)."""
    return repository.list_adrs(session, search=q, statuses=statuses or (), tags=tags or ())


@router.get("/{number}", response_model=AdrRead, responses=NOT_FOUND)
def get_adr(number: int, session: SessionDep) -> Adr:
    """Hakee yhden ADR:n numerolla."""
    return _get_or_404(session, number)


@router.patch("/{number}", response_model=AdrRead, responses={**NOT_FOUND, **CONFLICT})
def update_adr(number: int, data: AdrUpdate, session: SessionDep) -> Adr:
    """Muokkaa ehdotetun ADR:n sisältöä (ADR-007)."""
    adr = _get_or_404(session, number, for_update=True)
    try:
        return repository.update_adr(session, adr, data)
    except repository.AdrConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.put("/{number}/tags", response_model=AdrRead, responses=NOT_FOUND)
def change_tags(number: int, change: AdrTagsChange, session: SessionDep) -> Adr:
    """Vaihtaa ADR:n tagit. Sallittu kaikissa tiloissa (A-04, ADR-015)."""
    adr = _get_or_404(session, number, for_update=True)
    return repository.change_tags(session, adr, change)


@router.put("/{number}/status", response_model=AdrRead, responses={**NOT_FOUND, **CONFLICT})
def change_status(number: int, change: AdrStatusChange, session: SessionDep) -> Adr:
    """Vaihtaa ADR:n tilan ja tallentaa vaihtohetken (A-02, ADR-007)."""
    # Rivit lukitaan aina numerojärjestyksessä, jotta ristikkäiset korvaukset eivät lukkiudu.
    if change.superseded_by is not None and change.superseded_by < number:
        repository.get_adr(session, change.superseded_by, for_update=True)
    adr = _get_or_404(session, number, for_update=True)
    try:
        return repository.change_status(session, adr, change)
    except repository.AdrConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except repository.InvalidReplacementError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
