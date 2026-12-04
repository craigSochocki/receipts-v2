"""The election results files this project uses, one entry per file.

These are not FEC files: results come from the states, and the
general election file is published by Call the Map. The registry
shape follows fec/files.py, so a new results file joins as data
here, not as a new script.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ResultFile:
    """One results file: where it comes from, where it pins."""

    key: str  # our name for it: "general"
    file_name: str  # the published file: "races.csv"
    title: str  # plain words: "General election results"

    def url(self, cycle: int) -> str:
        return f"https://www.callthemap.com/results/data/{cycle}/{self.file_name}"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/results") / str(cycle) / self.key / self.file_name


FILES = {
    "general": ResultFile(key="general", file_name="races.csv", title="General election results"),
}
