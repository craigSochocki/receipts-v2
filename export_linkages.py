"""Export linkage counts by designation as a data file for the site.

Run from the repo root:

    python3 export_linkages.py

Reads the pinned candidate-committee linkage file through the
linkage reader and writes docs/linkages.json: one entry per
designation, with a display label, its description, and how
many linkages in the file carry it.
"""

import json
import logging
from collections import Counter
from pathlib import Path

from fec.files import FILES
from fec.linkage import Designation
from fec.linkage_reader import read_linkages

REPO_ROOT = Path(__file__).parent
PIN = REPO_ROOT / FILES["ccl"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "linkages.json"


def label(designation: Designation) -> str:
    words = designation.name.replace("_", " ").lower().split()
    return " ".join("PAC" if word == "pac" else word.capitalize() for word in words)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    counts = Counter(l.designation for l in read_linkages(PIN))
    designations = [
        {"designation": label(d), "description": d.description, "linkages": n}
        for d, n in counts.most_common()
    ]
    OUT.write_text(json.dumps(designations, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(designations)} designations, {sum(counts.values())} linkages.")


if __name__ == "__main__":
    main()
