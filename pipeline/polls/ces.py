"""The Cooperative Election Study (CES) on Harvard Dataverse: one dataset per survey year.

Each year's common content asks respondents how they would have voted on a handful of real roll
calls, which is the poll side of "Who got their way?" (challengers and polls plan, Task 2).

Dataset DOIs were read from CES's own data downloads page (tischcollege.tufts.edu, Dec 8, 2026).
The window starts with 2016, the survey fielded as the 115th Congress was elected (votes plan, choice 1).
Before any response file is read, each dataset's own record is saved, so its license and terms
are on file and checked (plan, Task 2: if they bar republishing figures, the step stops).
"""

import urllib.parse
from pathlib import Path

KEY = "ces"
DATAVERSE = "https://dataverse.harvard.edu"

# Harvard Dataverse turns away Python's default user agent with 403 Forbidden (seen on the PR 81
# dry run), so each request names this project and asks for JSON.
HEADERS = {
    "User-Agent": "receipts-v2 pipeline (https://github.com/craigSochocki/receipts-v2)",
    "Accept": "application/json",
}

DATASETS = {
    2016: "doi:10.7910/DVN/GDF6Z0",
    2017: "doi:10.7910/DVN/3STEZY",
    2018: "doi:10.7910/DVN/ZSBZ7K",
    2019: "doi:10.7910/DVN/WOT7O8",
    2020: "doi:10.7910/DVN/E9N6PH",
    2021: "doi:10.7910/DVN/OPQOCU",
    2022: "doi:10.7910/DVN/PR4L8P",
    2023: "doi:10.7910/DVN/JQJTCC",
    2024: "doi:10.7910/DVN/X11EP6",
    2025: "doi:10.7910/DVN/DFUGJR",
}


def dataset_url(year: int) -> str:
    """Dataverse's native API record for one year's dataset: its license, terms and file list."""
    query = urllib.parse.urlencode({"persistentId": DATASETS[year]})
    return f"{DATAVERSE}/api/datasets/:persistentId/?{query}"


def dataset_path(raw_dir: Path, cycle: int, year: int) -> Path:
    return raw_dir / str(cycle) / KEY / str(year) / "dataset.json"


def license_of(record: dict) -> str:
    """The license a dataset record names, or its custom terms when it names none."""
    version = record["data"]["latestVersion"]
    license_ = version.get("license")
    if isinstance(license_, dict):
        return f"{license_.get('name')} ({license_.get('uri')})"
    if license_:
        return str(license_)
    return f"custom terms: {version.get('termsOfUse') or 'none stated'}"


def file_lines(record: dict) -> list[str]:
    """Each file a dataset record lists: name, size, and whether Dataverse ingested it as a table."""
    return [
        f"{entry['dataFile'].get('filename')} · {entry['dataFile'].get('filesize'):,} bytes"
        f" · {'table' if entry['dataFile'].get('tabularData') else 'file'}"
        f"{' · restricted' if entry.get('restricted') else ''}"
        for entry in record["data"]["latestVersion"].get("files", [])
    ]
