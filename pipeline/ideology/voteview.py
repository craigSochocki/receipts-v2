"""Voteview's DW-NOMINATE scores: where each member's roll call votes place them from left to right.

Member summaries v2, part 2 (Craig, Dec 16, 2026: "Voteview plus our democracy test"). Voteview
(UCLA, voteview.com) scores every member of Congress from their roll call votes. The first dimension
runs from -1 (left) to +1 (right). The member files are free to download and reuse; the site asks
users to cite Lewis, Poole, Rosenthal, Boche, Rudkin and Sonnet, "Voteview: Congressional Roll-Call
Votes Database".

One file per Congress, this one and the last, matching the window the summaries' party breaks use.
"""

from pathlib import Path

KEY = "voteview"
CONGRESSES = (118, 119)
CITATION = (
    "Lewis, Jeffrey B., Keith Poole, Howard Rosenthal, Adam Boche, Aaron Rudkin, and Luke Sonnet. "
    "Voteview: Congressional Roll-Call Votes Database. https://voteview.com/"
)


def file_name(congress: int) -> str:
    return f"HS{congress}_members.csv"


def url(congress: int) -> str:
    return f"https://voteview.com/static/data/out/members/{file_name(congress)}"


def path(raw_dir: Path, cycle: int, congress: int) -> Path:
    return raw_dir / str(cycle) / KEY / file_name(congress)
