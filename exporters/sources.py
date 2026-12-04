"""Export the pinned files' notes as the site's data file.

Run from the repo root:

    python3 -m exporters.sources

Reads every SOURCE.md note under data/fec/ and data/results/
and writes docs/sources.json, which the site's page reads to
fill its data-sources table. The notes stay the one home of
the facts; this file is only their copy for the browser.
"""

import json
import logging
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
NOTES = sorted((REPO_ROOT / "data/fec").glob("*/*/SOURCE.md")) + sorted(
    (REPO_ROOT / "data/results").glob("*/*/SOURCE.md")
)
OUT = REPO_ROOT / "docs" / "sources.json"


def read_note(path: Path) -> dict:
    lines = path.read_text().splitlines()
    rows = next(line.split(":", 1)[1] for line in lines if line.startswith("Rows:"))
    downloaded = next(line.split(":", 1)[1] for line in lines if line.startswith("Downloaded:"))
    url = next(line.split(":", 1)[1] for line in lines if line.startswith("Source:"))
    return {
        "source": lines[0].removeprefix("# "),
        "url": url.strip(),
        "rows": int(rows.replace(",", "").strip()),
        "updated": downloaded.strip(),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sources = [read_note(path) for path in NOTES]
    OUT.write_text(json.dumps(sources, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(sources)} source(s).")


if __name__ == "__main__":
    main()
