"""Display labels for the FEC's coded enums and for candidates."""

from enum import Enum

from fec.candidate import Candidate, Office


def label(member: Enum) -> str:
    words = member.name.replace("_", " ").lower().split()
    return " ".join("PAC" if word == "pac" else word.capitalize() for word in words)


def seat(candidate: Candidate) -> str:
    text = label(candidate.office)
    if candidate.office is Office.HOUSE and candidate.district:
        text += f" {candidate.district}"
    return text


def race(candidate: Candidate) -> str:
    return f"{candidate.state} {seat(candidate)}"
