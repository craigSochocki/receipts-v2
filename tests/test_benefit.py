from fec.candidate import CandidateId
from fec.candidate_money import CandidateMoney
from results.benefit import opponent_benefit


def money_with_udp_against(cents: int) -> CandidateMoney:
    money = CandidateMoney()
    money.udp_against_cents = cents
    return money


def test_benefit_credits_the_opponent_of_the_target() -> None:
    a, b = CandidateId("H0XX00001"), CandidateId("H0XX00002")
    money = {a: CandidateMoney(), b: money_with_udp_against(500)}
    benefit = opponent_benefit(money, [[a, b]])
    assert benefit[a] == {b: 500}
    assert benefit[b] == {}


def test_benefit_credits_every_opponent_in_a_multi_candidate_race() -> None:
    a, b, c = (CandidateId(f"H0XX0000{i}") for i in (1, 2, 3))
    money = {a: CandidateMoney(), b: money_with_udp_against(700), c: CandidateMoney()}
    benefit = opponent_benefit(money, [[a, b, c]])
    assert benefit[a] == {b: 700}
    assert benefit[c] == {b: 700}


def test_benefit_adds_up_across_a_primary_and_the_general() -> None:
    a, b, c = (CandidateId(f"H0XX0000{i}") for i in (1, 2, 3))
    money = {
        a: CandidateMoney(),
        b: money_with_udp_against(100),
        c: money_with_udp_against(200),
    }
    benefit = opponent_benefit(money, [[a, b], [a, c]])
    assert benefit[a] == {b: 100, c: 200}


def test_no_udp_spending_no_benefit() -> None:
    a, b = CandidateId("H0XX00001"), CandidateId("H0XX00002")
    money = {a: CandidateMoney(), b: CandidateMoney()}
    assert opponent_benefit(money, [[a, b]]) == {}
