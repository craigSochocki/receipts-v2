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
    inner_name: str  # the file inside the zip: "cm.txt", or "webl{yy}.txt" where it names the cycle
    title: str  # plain words: "Committee master"

    def zip_name(self, cycle: int) -> str:
        return f"{self.key}{cycle % 100:02d}.zip"

    def file_name(self, cycle: int) -> str:
        return self.inner_name.format(yy=f"{cycle % 100:02d}")

    def url(self, cycle: int) -> str:
        base = "https://www.fec.gov/files/bulk-downloads"
        return f"{base}/{cycle}/{self.zip_name(cycle)}"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/fec") / str(cycle) / self.key / self.file_name(cycle)


FILES = {
    "cm": FecFile(key="cm", inner_name="cm.txt", title="Committee master"),
    "cn": FecFile(key="cn", inner_name="cn.txt", title="Candidate master"),
    "ccl": FecFile(key="ccl", inner_name="ccl.txt", title="Candidate-committee linkage"),
    "pas2": FecFile(key="pas2", inner_name="itpas2.txt", title="Committee money for and against candidates"),
    "webl": FecFile(key="webl", inner_name="webl{yy}.txt", title="Candidate summary"),
    "weball": FecFile(key="weball", inner_name="weball{yy}.txt", title="Candidate summary, all offices"),
    "oth": FecFile(key="oth", inner_name="itoth.txt", title="Committee to committee transactions"),
    "oppexp": FecFile(key="oppexp", inner_name="oppexp.txt", title="Operating expenditures"),
    "indiv": FecFile(key="indiv", inner_name="itcont.txt", title="Individual contributions"),
    "webk": FecFile(key="webk", inner_name="webk{yy}.txt", title="Committee summary, PACs and parties"),
}


@dataclass(frozen=True)
class DirectFecFile:
    """One FEC bulk file published as a plain file, not a zip.

    The refresh routine fetches the zipped files above; a direct
    file is pinned by hand, like the results files.
    """

    key: str  # our name for it: "ie"
    file_name: str  # the published file: "independent_expenditure_2026.csv"
    title: str  # plain words: "Independent expenditures, itemized"
    url_override: str | None = None  # set when the file lives outside the cycle folder

    def url(self, cycle: int) -> str:
        if self.url_override is not None:
            return self.url_override
        base = "https://www.fec.gov/files/bulk-downloads"
        return f"{base}/{cycle}/{self.file_name}"

    def pinned_path(self, cycle: int) -> Path:
        return Path("data/fec") / str(cycle) / self.key / self.file_name


DIRECT_FILES = {
    "ie": DirectFecFile(
        key="ie",
        file_name="independent_expenditure_2026.csv",
        title="Independent expenditures, itemized",
    ),
    "ec": DirectFecFile(
        key="ec",
        file_name="ElectioneeringComm_2026.csv",
        title="Electioneering communications",
    ),
    "comcost": DirectFecFile(
        key="comcost",
        file_name="CommunicationCosts_2026.csv",
        title="Communication costs",
    ),
    "committee_summary": DirectFecFile(
        key="committee_summary",
        file_name="committee_summary_2026.csv",
        title="Committee summary, all committees",
    ),
    "leadership": DirectFecFile(
        key="leadership",
        file_name="leadership2026.csv",
        title="Leadership PAC sponsors",
        url_override="https://www.fec.gov/files/bulk-downloads/data.fec.gov/leadership2026.csv",
    ),
}
