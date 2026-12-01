"""ADR:n elinkaaren säännöt ilman tietokantaa (A-02, ADR-007)."""

import pytest

from api.adr.lifecycle import ALLOWED_TRANSITIONS, can_edit, can_transition
from api.adr.models import AdrStatus

P, A, R, S = (
    AdrStatus.PROPOSED,
    AdrStatus.ACCEPTED,
    AdrStatus.REJECTED,
    AdrStatus.SUPERSEDED,
)


@pytest.mark.parametrize(("current", "target"), [(P, A), (P, R), (A, S)])
def test_allowed_transitions(current: AdrStatus, target: AdrStatus) -> None:
    assert can_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [(P, S), (A, P), (A, R), (R, P), (R, A), (S, A), (S, P), (P, P), (A, A)],
)
def test_forbidden_transitions(current: AdrStatus, target: AdrStatus) -> None:
    assert not can_transition(current, target)


def test_rejected_and_superseded_are_final() -> None:
    assert ALLOWED_TRANSITIONS[R] == frozenset()
    assert ALLOWED_TRANSITIONS[S] == frozenset()


def test_only_proposed_adr_can_be_edited() -> None:
    assert can_edit(P)
    assert not any(can_edit(status) for status in (A, R, S))
