from fec.candidate import CandidateId
from fec.candidate_money import AIPAC, UDP, corporate_pac_totals, money_by_candidate
from fec.committee import Committee, CommitteeId, CommitteeType, OrganizationType
from fec.transaction import Transaction, TransactionKind

CANDIDATE = CandidateId("H0AL01055")
OTHER_COMMITTEE = CommitteeId("C00000001")


def transaction(
    committee_id: CommitteeId,
    kind: TransactionKind,
    amount_cents: int,
    memo_text: str = "",
    candidate_id=CANDIDATE,
) -> Transaction:
    return Transaction(
        sub_id=1,
        committee_id=committee_id,
        candidate_id=candidate_id,
        kind=kind,
        amount_cents=amount_cents,
        date=None,
        memo_text=memo_text,
        memo_entry=False,
    )


def committee(committee_id: str, type_code: str, org_code: str) -> Committee:
    return Committee(
        id=CommitteeId(committee_id),
        name="TEST COMMITTEE",
        committee_type=CommitteeType.from_code(type_code),
        organization_type=OrganizationType.from_code(org_code),
    )


def test_aipac_own_contributions_count_and_net_as_filed():
    money = money_by_candidate(
        [
            transaction(AIPAC, TransactionKind.CONTRIBUTION, 500_00),
            transaction(AIPAC, TransactionKind.CONTRIBUTION, -200_00),
        ]
    )
    assert money[CANDIDATE].aipac_own_cents == 300_00
    assert money[CANDIDATE].aipac_cents == 300_00


def test_a_transmitted_earmark_counts_as_earmarked():
    money = money_by_candidate(
        [
            transaction(
                AIPAC,
                TransactionKind.CONTRIBUTION,
                100_00,
                "EARMARK OF JANE DOE. TRANSMITTED BY CHECK",
            )
        ]
    )
    assert money[CANDIDATE].aipac_earmarked_cents == 100_00
    assert money[CANDIDATE].aipac_own_cents == 0


def test_a_voided_earmark_counts_nowhere_in_the_aipac_figure():
    # A void row is a refund to the donor, never a receipt.
    money = money_by_candidate(
        [
            transaction(
                AIPAC,
                TransactionKind.CONTRIBUTION,
                -100_00,
                "VOID: REFUNDED EARMARK OF JANE DOE",
            ),
            transaction(AIPAC, TransactionKind.CONTRIBUTION, 0, "VOID: EARMARK OF JANE DOE"),
        ]
    )
    assert money[CANDIDATE].aipac_earmarked_cents == 0
    assert money[CANDIDATE].aipac_own_cents == 0
    assert money[CANDIDATE].aipac_cents == 0


def test_another_committees_earmark_is_a_plain_contribution():
    money = money_by_candidate(
        [transaction(OTHER_COMMITTEE, TransactionKind.CONTRIBUTION, 100_00, "EARMARK OF JANE DOE")]
    )
    assert money[CANDIDATE].contributions_cents == 100_00
    assert money[CANDIDATE].aipac_cents == 0


def test_in_kind_contributions_count_as_contributions():
    money = money_by_candidate(
        [transaction(OTHER_COMMITTEE, TransactionKind.IN_KIND_CONTRIBUTION, 50_00)]
    )
    assert money[CANDIDATE].contributions_cents == 50_00


def test_udp_spending_lands_for_and_against_separately():
    money = money_by_candidate(
        [
            transaction(UDP, TransactionKind.INDEPENDENT_EXPENDITURE_FOR, 700_00),
            transaction(UDP, TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST, 900_00),
        ]
    )
    assert money[CANDIDATE].udp_for_cents == 700_00
    assert money[CANDIDATE].udp_against_cents == 900_00
    assert money[CANDIDATE].ie_for_cents == 700_00
    assert money[CANDIDATE].ie_against_cents == 900_00


def test_a_udp_contribution_is_not_udp_spending():
    money = money_by_candidate([transaction(UDP, TransactionKind.CONTRIBUTION, 100_00)])
    assert money[CANDIDATE].udp_for_cents == 0
    assert money[CANDIDATE].udp_against_cents == 0
    assert money[CANDIDATE].contributions_cents == 100_00


def test_money_by_candidate_skips_candidateless_rows_and_reads_zeros():
    money = money_by_candidate(
        [transaction(OTHER_COMMITTEE, TransactionKind.CONTRIBUTION, 100_00, candidate_id=None)]
    )
    assert money[CANDIDATE].contributions_cents == 0
    assert money[CANDIDATE].total_cents == 0


def test_corporate_pac_totals_count_only_corporate_pacs():
    committees = {
        CommitteeId("C00000001"): committee("C00000001", "Q", "C"),
        CommitteeId("C00000002"): committee("C00000002", "Q", "L"),
        CommitteeId("C00000003"): committee("C00000003", "X", "C"),
    }
    transactions = [
        transaction(CommitteeId("C00000001"), TransactionKind.CONTRIBUTION, 100_00),
        transaction(CommitteeId("C00000001"), TransactionKind.IN_KIND_CONTRIBUTION, 10_00),
        transaction(CommitteeId("C00000002"), TransactionKind.CONTRIBUTION, 200_00),
        transaction(CommitteeId("C00000003"), TransactionKind.CONTRIBUTION, 400_00),
        transaction(CommitteeId("C00000009"), TransactionKind.CONTRIBUTION, 800_00),
    ]
    totals = corporate_pac_totals(transactions, committees)
    assert totals[CANDIDATE] == 110_00
