from fec.candidate import CandidateId
from fec.committee import CommitteeId
from fec.linkage import Designation, Linkage, principal_committees

CANDIDATE = CandidateId("H0AL01055")


def linkage(committee: str, designation: str = "P", year: int = 2026, candidate=CANDIDATE) -> Linkage:
    return Linkage(
        candidate_id=candidate,
        committee_id=CommitteeId(committee),
        designation=Designation.from_code(designation),
        election_year=year,
        linkage_id=1,
    )


def test_designation_maps_blank_to_unknown():
    assert Designation.from_code("") is Designation.UNKNOWN


def test_principal_committees_picks_the_p_designation_for_the_year():
    result = principal_committees(
        [linkage("C00000001", "P", 2026), linkage("C00000002", "J", 2026)], 2026
    )
    assert result == {CANDIDATE: CommitteeId("C00000001")}


def test_principal_committees_breaks_a_tie_toward_the_highest_committee_id():
    result = principal_committees(
        [linkage("C00000009", "P", 2026), linkage("C00000003", "P", 2026)], 2026
    )
    assert result == {CANDIDATE: CommitteeId("C00000009")}


def test_principal_committees_ignores_other_years_and_candidateless_rows():
    result = principal_committees(
        [linkage("C00000001", "P", 2024), linkage("C00000002", "P", 2026, candidate=None)],
        2026,
    )
    assert result == {}
