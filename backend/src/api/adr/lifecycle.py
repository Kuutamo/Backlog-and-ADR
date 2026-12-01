"""ADR:n elinkaaren säännöt (A-02, ADR-007).

Ehdotettu ADR hyväksytään tai hylätään. Hyväksytty ADR voidaan myöhemmin korvata
toisella hyväksytyllä ADR:llä. Hylätty ja korvattu ovat lopullisia tiloja. Sisältöä
voi muokata vain ehdotusvaiheessa: hyväksytty päätös muuttuu vain korvaamalla.
"""

from api.adr.models import AdrStatus

ALLOWED_TRANSITIONS: dict[AdrStatus, frozenset[AdrStatus]] = {
    AdrStatus.PROPOSED: frozenset({AdrStatus.ACCEPTED, AdrStatus.REJECTED}),
    AdrStatus.ACCEPTED: frozenset({AdrStatus.SUPERSEDED}),
    AdrStatus.REJECTED: frozenset(),
    AdrStatus.SUPERSEDED: frozenset(),
}

STATUS_LABELS: dict[AdrStatus, str] = {
    AdrStatus.PROPOSED: "Ehdotettu",
    AdrStatus.ACCEPTED: "Hyväksytty",
    AdrStatus.REJECTED: "Hylätty",
    AdrStatus.SUPERSEDED: "Korvattu",
}


def can_transition(current: AdrStatus, target: AdrStatus) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


def can_edit(status: AdrStatus) -> bool:
    return status is AdrStatus.PROPOSED
