"""Which bill a roll call was on, read from the vote file the way each chamber prints it.

A bill's key is (congress, type, number), with the type as Congress.gov's API spells it: hr, s, hjres,
sjres, hconres, sconres, hres, sres. A roll call on anything else (a nomination, a quorum call, a motion
to adjourn, a treaty) has no bill.
"""

import re
from dataclasses import dataclass

from votes import house, senate

TYPES = ("hr", "s", "hjres", "sjres", "hconres", "sconres", "hres", "sres")
# The House Clerk prints "H R 6644", "H J RES 7", "S CON RES 12"; the Senate "H.R.", "S.J.Res.", "S.Con.Res.".
HOUSE_MEASURE = re.compile(r"(H|S)((?: J| CON)? RES| R)? (\d+)")


@dataclass(frozen=True, order=True)
class BillKey:
    congress: int
    bill_type: str
    number: int

    @property
    def name(self) -> str:
        """The file a bill's responses are saved under: hr6644."""
        return f"{self.bill_type}{self.number}"


def of_house_roll_call(roll_call: house.RollCall) -> BillKey | None:
    match = HOUSE_MEASURE.fullmatch(roll_call.legis_num or "")
    if match is None:
        return None
    chamber, kind, number = match.groups()
    bill_type = (chamber + (kind or "").replace(" ", "")).lower()
    if bill_type not in TYPES:
        return None
    return BillKey(roll_call.congress, bill_type, int(number))


def of_senate_roll_call(roll_call: senate.RollCall) -> BillKey | None:
    bill_type = (roll_call.document_type or "").replace(".", "").lower()
    if bill_type not in TYPES or not (roll_call.document_number or "").isdigit():
        return None
    return BillKey(roll_call.congress, bill_type, int(roll_call.document_number or ""))


# The Senate prints "S.Amdt. 1234"; the House Clerk prints the amendment's place in the bill's floor
# consideration ("33"), which Congress.gov's actions write as A033.
SENATE_AMENDMENT = re.compile(r"S\.\s*Amdt\.\s*(\d+)")


@dataclass(frozen=True, order=True)
class AmendmentVote:
    """An amendment a roll call was on, as its chamber's vote file names it: the Senate by its S.Amdt.
    number, the House by its place in the bill's floor consideration."""

    chamber: str  # "H" or "S"
    number: int


def amendment_of_house_roll_call(roll_call: house.RollCall) -> AmendmentVote | None:
    number = roll_call.amendment_num or ""
    return AmendmentVote("H", int(number)) if number.isdigit() else None


def amendment_of_senate_roll_call(roll_call: senate.RollCall) -> AmendmentVote | None:
    match = SENATE_AMENDMENT.fullmatch(roll_call.amendment_number or "")
    return AmendmentVote("S", int(match.group(1))) if match else None
