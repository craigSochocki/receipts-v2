"""The FEC bulk files this project uses, one entry per file.

The refresh routine reads this registry, so a new file family
joins as data here, not as a new script.
"""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FecFile:
    """One FEC bulk file: where it comes from, where it pins."""

    key: str  # our name for it: "cm"
    inner_name: str  # the file inside the zip: "cm.txt"
    title: str  # plain words: "Committee master"

    def zip_name(self, cycle: int) -> str:
        return f"{self.key}{cycle % 100:02d}.zip"

    def url(self, cycle: int) -> str:
        base = "https://www.fec.gov/files/bulk-downloads"
        return f"{base}/{cycle}/{self.zip_name(cycle)}"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/fec") / str(cycle) / self.key / self.inner_name


FILES = {
    "cm": FecFile(key="cm", inner_name="cm.txt", title="Committee master"),
    "cn": FecFile(key="cn", inner_name="cn.txt", title="Candidate master"),
    "ccl": FecFile(key="ccl", inner_name="ccl.txt", title="Candidate-committee linkage"),
    "pas2": FecFile(key="pas2", inner_name="itpas2.txt", title="Committee money for and against candidates"),
}
