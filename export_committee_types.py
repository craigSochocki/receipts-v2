"""Export committee-type counts as a data file for the site.

Run from the repo root:

    python3 export_committee_types.py

Reads the pinned committee master through the committee reader
and writes docs/committee_types.json: one entry per committee
type, with a display label, its description, and how many
committees in the file have that type.
"""

import json
import logging
from collections import Counter
from pathlib import Path

from fec.committee import CommitteeType
from fec.committee_reader import read_committees
from fec.files import FILES

REPO_ROOT = Path(__file__).parent
PIN = REPO_ROOT / FILES["cm"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "committee_types.json"


def label(committee_type: CommitteeType) -> str:
    words = committee_type.name.replace("_", " ").lower().split()
    return " ".join("PAC" if word == "pac" else word.capitalize() for word in words)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    counts = Counter(c.committee_type for c in read_committees(PIN))
    types = [
        {"type": label(t), "description": t.description, "committees": n}
        for t, n in counts.most_common()
    ]
    OUT.write_text(json.dumps(types, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(types)} types, {sum(counts.values())} committees.")


if __name__ == "__main__":
    main()
