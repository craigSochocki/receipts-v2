"""Build the site: one HTML page from whatever data files exist.

Each module writes a small JSON file into data/ when it runs:

    {"heading": "AIPAC, 2026", "lines": ["1,311 rows", "Total $2,708,055"]}

This script renders one section per known part of the page. A part
with no data file yet says so, so the page always shows honestly
what exists today and grows as modules land.

Run: python3 build_site.py
"""

import html
import json
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
PAGE_FILE = ROOT / "docs" / "index.html"

# The parts of the page, in order: (data file name, section title).
SECTIONS = [
    ("money", "Money pulled so far"),
    ("members", "Members and their money"),
    ("verdicts", "Verdicts: flags and tiers"),
]

STYLE = """
body { font-family: system-ui, sans-serif; margin: 2rem auto;
       max-width: 40rem; padding: 0 1rem; line-height: 1.5; }
h1 { margin-bottom: 0.25rem; }
.note, .empty { color: #666; }
section { margin-top: 2rem; }
"""


def section_html(name, title):
    data_file = DATA_DIR / f"{name}.json"
    if not data_file.exists():
        return f'<section><h2>{title}</h2><p class="empty">Not built yet.</p></section>'
    data = json.loads(data_file.read_text())
    lines = "\n".join(f"<li>{html.escape(line)}</li>" for line in data["lines"])
    return f'<section><h2>{html.escape(data["heading"])}</h2><ul>{lines}</ul></section>'


def main():
    sections = [section_html(name, title) for name, title in SECTIONS]
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Receipts</title>
<style>{STYLE}</style>
</head>
<body>
<h1>The Receipts</h1>
<p>Every person in Congress, and the money behind them, from FEC filings.</p>
<p class="note">Layer 1, money, is being built. This page shows
everything the code can honestly show today.</p>
{chr(10).join(sections)}
</body>
</html>
"""
    PAGE_FILE.parent.mkdir(exist_ok=True)
    PAGE_FILE.write_text(page)
    built = sum((DATA_DIR / f"{name}.json").exists() for name, _ in SECTIONS)
    print(f"Wrote {PAGE_FILE.relative_to(ROOT)}: {len(SECTIONS)} sections, {built} with data.")


if __name__ == "__main__":
    main()
