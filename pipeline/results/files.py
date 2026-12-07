"""The election results files this project uses, one entry per file.

These are not FEC files: results come from the states, and the
general election file is published by Call the Map. The registry
shape follows fec/files.py, so a new results file joins as data
here, not as a new script.
"""

from dataclasses import dataclass
from pathlib import Path

from fec.candidate import State


@dataclass(frozen=True)
class ResultFile:
    """One results file: where it comes from, where it pins."""

    key: str  # our name for it: "general"
    file_name: str  # the published file: "races.csv"
    title: str  # plain words: "General election results"

    def url(self, cycle: int) -> str:
        return f"{call_the_map_data(cycle)}/{self.file_name}"

    def manifest_url(self, cycle: int) -> str:
        """Call the Map's list of its files with their SHA-256, from its data page."""
        return f"{call_the_map_data(cycle)}/manifest.json"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/results") / str(cycle) / self.key / self.file_name


def call_the_map_data(cycle: int) -> str:
    return f"https://www.callthemap.com/results/data/{cycle}"


FILES = {
    "general": ResultFile(key="general", file_name="races.csv", title="General election results"),
}


@dataclass(frozen=True)
class RosterFile:
    """Who serves in Congress, from the @unitedstates congress-legislators project.

    Public domain (CC0). The address is the one its README lists.
    Each member carries their Bioguide ID and every FEC candidate ID.
    """

    key: str  # our name for it: "legislators"
    file_name: str  # the published file: "legislators-current.json"
    title: str  # plain words: "Members of Congress now serving"

    def url(self) -> str:
        return f"https://unitedstates.github.io/congress-legislators/{self.file_name}"


LEGISLATORS = RosterFile(
    key="legislators",
    file_name="legislators-current.json",
    title="Members of Congress now serving",
)
# Members who have left: the 119th's seats keep whoever held them, even after they go.
LEGISLATORS_HISTORICAL = RosterFile(
    key="legislators",
    file_name="legislators-historical.json",
    title="Members of Congress who have left",
)
ROSTER_FILES = (LEGISLATORS, LEGISLATORS_HISTORICAL)


@dataclass(frozen=True)
class PrimaryFile:
    """One state's primary results file, published by OpenElections.

    OpenElections collects the state's own published county
    results; one file carries the state's whole primary.
    """

    state: State
    file_name: str  # the published file: "20260804__mi__primary__county.csv"
    title: str  # plain words: "Michigan primary results"

    def url(self, cycle: int) -> str:
        repo = f"openelections-data-{self.state.code.lower()}"
        return f"https://raw.githubusercontent.com/openelections/{repo}/master/{cycle}/{self.file_name}"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/results") / str(cycle) / "primary" / self.state.code.lower() / self.file_name


PRIMARY_FILES = {
    2026: {
        State.MICHIGAN: PrimaryFile(
            state=State.MICHIGAN,
            file_name="20260804__mi__primary__county.csv",
            title="Michigan primary results",
        ),
    },
}
