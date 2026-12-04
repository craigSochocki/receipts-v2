"""Export transaction counts and totals by kind as a data file for the site.

Run from the repo root:

    python3 -m exporters.money

Reads the pinned pas2 file through the transaction reader and
writes docs/money.json: the last transaction date in the file,
and one entry per transaction kind, with a display label, its
description, how many transactions the file holds of that kind,
and their total in exact cents. The kinds are never added
together: a contribution and an independent expenditure are
different acts, and no figure here blends them.
"""

import json
import logging
from collections import Counter, defaultdict
from pathlib import Path

from fec.files import FILES
from fec.labels import label
from fec.transaction import TransactionKind
from fec.transaction_reader import read_transactions

REPO_ROOT = Path(__file__).parent.parent
PIN = REPO_ROOT / FILES["pas2"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "money.json"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    transactions = read_transactions(PIN)
    counts = Counter(t.kind for t in transactions)
    totals: defaultdict[TransactionKind, int] = defaultdict(int)
    for t in transactions:
        totals[t.kind] += t.amount_cents
    kinds = [
        {"kind": label(k), "description": k.description,
         "transactions": n, "total_cents": totals[k]}
        for k, n in counts.most_common()
    ]
    through = max(t.date for t in transactions if t.date is not None)
    data = {"through": through.isoformat(), "kinds": kinds}
    OUT.write_text(json.dumps(data, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(kinds)} kinds, {len(transactions)} transactions.")


if __name__ == "__main__":
    main()
