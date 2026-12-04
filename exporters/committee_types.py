"""Export committee-type counts as a data file for the site.

Run from the repo root:

    python3 -m exporters.committee_types

Reads the pinned committee master through the committee reader
and writes docs/committee_types.json: one entry per committee
type, with a display label, its description, and how many
committees in the file have that type.
"""

import json
import logging
from collections import Counter
from pathlib import Path

from fec.committee_reader import read_committees
from fec.files import FILES
from fec.labels import label

REPO_ROOT = Path(__file__).parent.parent
PIN = REPO_ROOT / FILES["cm"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "committee_types.json"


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
