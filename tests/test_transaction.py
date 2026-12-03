import pytest

from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.transaction import Transaction, TransactionKind


def transaction(kind: TransactionKind, memo_text: str = "") -> Transaction:
    return Transaction(
        sub_id=1,
        committee_id=CommitteeId("C00000001"),
        candidate_id=CandidateId("H0AL01055"),
        kind=kind,
        amount_cents=100_00,
        date=None,
        memo_text=memo_text,
        memo_entry=False,
    )


def test_transaction_kind_maps_a_known_code():
    assert TransactionKind.from_code("24E") is TransactionKind.INDEPENDENT_EXPENDITURE_FOR


def test_transaction_kind_raises_on_an_unseen_code():
    # TransactionKind has no UNKNOWN member: every pas2 row
    # carries one of the seven codes.
    with pytest.raises(ValueError):
        TransactionKind.from_code("24Q")


def test_is_earmarked_matches_at_any_capitalization():
    assert transaction(TransactionKind.CONTRIBUTION, "EARMARK OF JANE DOE").is_earmarked()
    assert transaction(TransactionKind.CONTRIBUTION, "Earmarked contribution").is_earmarked()
    assert not transaction(TransactionKind.CONTRIBUTION, "").is_earmarked()
    assert not transaction(TransactionKind.CONTRIBUTION, "SEE BELOW").is_earmarked()


def test_is_independent_expenditure_for_the_two_ie_kinds_only():
    assert transaction(TransactionKind.INDEPENDENT_EXPENDITURE_FOR).is_independent_expenditure()
    assert transaction(TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST).is_independent_expenditure()
    assert not transaction(TransactionKind.CONTRIBUTION).is_independent_expenditure()
    assert not transaction(TransactionKind.COORDINATED_PARTY_EXPENDITURE).is_independent_expenditure()
