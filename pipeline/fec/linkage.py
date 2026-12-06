"""Linkages: which committees belong to which candidates.

A Linkage is one row of the candidate-committee linkage file,
stated as facts. It holds IDs, not objects: some IDs in the file
resolve to no candidate or committee in this cycle's masters,
and a linkage stays true whether or not its neighbors are known.

Two rows in the 2026 file name no candidate at all: the FEC parks
the committee's own ID in the candidate column for committees
with no candidate. Those read as candidate_id None.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from fec.candidate import CandidateId
from fec.coded_enum import CodedEnum
from fec.committee import CommitteeId


class Designation(CodedEnum):
    """The FEC's committee designation codes, as the linkage file states them."""

    UNKNOWN = ("", "The file does not state a designation for this linkage.")
    AUTHORIZED = ("A", "Authorized by a candidate to raise and spend money on their behalf.")
    LOBBYIST_REGISTRANT_PAC = ("B", "A PAC of a registered lobbyist or lobbying organization.")
    LEADERSHIP_PAC = ("D", "A leadership PAC: sponsored by a candidate or officeholder, it raises money to support others.")
    JOINT_FUNDRAISER = ("J", "A joint fundraising committee, raising money for a candidate together with other committees.")
    PRINCIPAL_CAMPAIGN_COMMITTEE = ("P", "The candidate's own principal campaign committee.")
    UNAUTHORIZED = ("U", "Not authorized by any candidate.")


@dataclass(frozen=True)
class Linkage:
    candidate_id: CandidateId | None
    committee_id: CommitteeId
    designation: Designation
    election_year: int
    linkage_id: int

    def is_principal_campaign_committee(self) -> bool:
        return self.designation is Designation.PRINCIPAL_CAMPAIGN_COMMITTEE


def principal_committees(
    linkages: Iterable[Linkage], election_year: int
) -> dict[CandidateId, CommitteeId]:
    """Each candidate's principal campaign committee for one year.

    A candidate can hold two in a year, an earlier registration
    and its successor; committee IDs are issued in order, so the
    highest ID is the current committee.
    """
    principal: dict[CandidateId, CommitteeId] = {}
    for linkage in linkages:
        if (
            linkage.candidate_id is not None
            and linkage.is_principal_campaign_committee()
            and linkage.election_year == election_year
        ):
            current = principal.get(linkage.candidate_id)
            if current is None or linkage.committee_id.value > current.value:
                principal[linkage.candidate_id] = linkage.committee_id
    return principal
