from fec.candidate import CandidateId
from results.benefit import opponent_benefit
from results.race import Stage

A = CandidateId("H0XX00001")
B = CandidateId("H0XX00002")
C = CandidateId("H0XX00003")


def test_benefit_credits_the_opponent_of_the_target() -> None:
    udp_against = {B: {Stage.GENERAL: 500}}
    benefit = opponent_benefit(udp_against, [(Stage.GENERAL, [A, B])])
    assert benefit[A] == {B: 500}
    assert benefit[B] == {}


def test_benefit_credits_every_opponent_in_a_multi_candidate_race() -> None:
    udp_against = {B: {Stage.GENERAL: 700}}
    benefit = opponent_benefit(udp_against, [(Stage.GENERAL, [A, B, C])])
    assert benefit[A] == {B: 700}
    assert benefit[C] == {B: 700}


def test_benefit_adds_up_across_a_primary_and_the_general() -> None:
    udp_against = {B: {Stage.PRIMARY: 100}, C: {Stage.GENERAL: 200}}
    benefit = opponent_benefit(
        udp_against, [(Stage.PRIMARY, [A, B]), (Stage.GENERAL, [A, C])]
    )
    assert benefit[A] == {B: 100, C: 200}


def test_a_primary_attack_does_not_credit_general_election_opponents() -> None:
    udp_against = {B: {Stage.PRIMARY: 900}}
    benefit = opponent_benefit(udp_against, [(Stage.GENERAL, [A, B])])
    assert benefit[A] == {}


def test_no_udp_spending_no_benefit() -> None:
    assert opponent_benefit({}, [(Stage.GENERAL, [A, B])]) == {}
