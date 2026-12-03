"""Linkages: which committees belong to which candidates.

A Linkage is one row of the candidate-committee linkage file,
stated as facts. It holds IDs, not objects: some IDs in the file
resolve to no candidate or committee in this cycle's masters,
and a linkage stays true whether or not its neighbors are known.

Two rows in the 2026 file name no candidate at all: the FEC parks
the committee's own ID in the candidate column for committees
with no candidate. Those read as candidate_id None.
"""

from dataclasses import dataclass
from enum import Enum

from fec.candidate import CandidateId
from fec.committee import CommitteeId


class Designation(Enum):
    """The FEC's committee designation codes, as the linkage file states them."""

    UNKNOWN = ("", "The file does not state a designation for this linkage.")
    AUTHORIZED = ("A", "Authorized by a candidate to raise and spend money on their behalf.")
    LOBBYIST_REGISTRANT_PAC = ("B", "A PAC of a registered lobbyist or lobbying organization.")
    LEADERSHIP_PAC = ("D", "A leadership PAC: sponsored by a candidate or officeholder, it raises money to support others.")
    JOINT_FUNDRAISER = ("J", "A joint fundraising committee, raising money for a candidate together with other committees.")
    PRINCIPAL_CAMPAIGN_COMMITTEE = ("P", "The candidate's own principal campaign committee.")
    UNAUTHORIZED = ("U", "Not authorized by any candidate.")

    def __init__(self, code: str, description: str) -> None:
        self.code = code
        self.description = description

    @classmethod
    def from_code(cls, code: str) -> "Designation":
        for member in cls:
            if member.code == code:
                return member
        raise ValueError(f"Unknown designation code: {code!r}")


@dataclass(frozen=True)
class Linkage:
    candidate_id: CandidateId | None
    committee_id: CommitteeId
    designation: Designation
    election_year: int
    linkage_id: int

    def is_principal_campaign_committee(self) -> bool:
        return self.designation is Designation.PRINCIPAL_CAMPAIGN_COMMITTEE
