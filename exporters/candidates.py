"""Export candidate counts by office as a data file for the site.

Run from the repo root:

    python3 -m exporters.candidates

Reads the pinned candidate master through the candidate reader
and writes docs/candidates.json: one entry per office, with how
many candidacies the file holds and how many are for 2026. The
file holds candidacies for many election years, so both numbers
are shown.
"""

import json
import logging
from collections import Counter
from pathlib import Path

from fec.candidate_reader import read_candidates
from fec.files import FILES
from fec.labels import label

REPO_ROOT = Path(__file__).parent.parent
PIN = REPO_ROOT / FILES["cn"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "candidates.json"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = read_candidates(PIN)
    in_file = Counter(c.office for c in candidates)
    running_2026 = Counter(c.office for c in candidates if c.election_year == 2026)
    offices = [
        {
            "office": label(office),
            "in_file": count,
            "running_2026": running_2026[office],
        }
        for office, count in in_file.most_common()
    ]
    OUT.write_text(json.dumps(offices, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(offices)} offices, {sum(in_file.values())} candidacies.")


if __name__ == "__main__":
    main()
