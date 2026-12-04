from fec.candidate import Candidate, CandidateId, Office, Party, State
from fec.labels import seat


def candidate(office: Office, district: str = "") -> Candidate:
    return Candidate(
        id=CandidateId("S2MI00123"),
        name="DOE, JANE",
        office=office,
        state=State.MICHIGAN,
        district=district,
        party=Party.DEMOCRATIC,
        election_year=2026,
    )


def test_seat_for_a_senator_is_just_senate():
    assert seat(candidate(Office.SENATE)) == "Senate"


def test_seat_for_a_house_candidate_carries_the_district():
    assert seat(candidate(Office.HOUSE, "07")) == "House 07"


def test_seat_for_a_house_candidate_without_a_district_is_just_house():
    assert seat(candidate(Office.HOUSE)) == "House"
