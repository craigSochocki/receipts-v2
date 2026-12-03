"""Export the roster of candidates running in 2026 as a data file for the site.

Run from the repo root:

    python3 export_roster.py

Reads the pinned candidate master, committee master, linkage
file, and pas2 file through their readers and writes
docs/roster.json: one entry per candidate running in 2026, with
their party as filed, their principal campaign committee, and
the committee money around them. Contributions, independent
spending for, and independent spending against are different
acts and stay in separate columns. Thirteen candidates have two
principal committees in the 2026 linkage rows, an earlier
registration and its successor; the roster names the most
recently registered one, because committee IDs are issued in
order.
"""

import json
import logging
from collections import defaultdict
from pathlib import Path

from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.files import FILES
from fec.labels import race
from fec.linkage import Designation
from fec.linkage_reader import read_linkages
from fec.transaction import TransactionKind
from fec.transaction_reader import read_transactions

REPO_ROOT = Path(__file__).parent
CANDIDATES_PIN = REPO_ROOT / FILES["cn"].pinned_path(2026)
COMMITTEES_PIN = REPO_ROOT / FILES["cm"].pinned_path(2026)
LINKAGES_PIN = REPO_ROOT / FILES["ccl"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FILES["pas2"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "roster.json"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    committees = {c.id: c.name for c in read_committees(COMMITTEES_PIN)}

    principal = {}
    for linkage in read_linkages(LINKAGES_PIN):
        if (
            linkage.candidate_id in candidates
            and linkage.designation is Designation.PRINCIPAL_CAMPAIGN_COMMITTEE
            and linkage.election_year == 2026
        ):
            current = principal.get(linkage.candidate_id)
            if current is None or linkage.committee_id.value > current.value:
                principal[linkage.candidate_id] = linkage.committee_id

    transactions = read_transactions(PAS2_PIN)

    def totals_for(kinds: set) -> dict:
        totals = defaultdict(int)
        for t in transactions:
            if t.kind in kinds and t.candidate_id in candidates:
                totals[t.candidate_id] += t.amount_cents
        return totals

    contributions = totals_for({TransactionKind.CONTRIBUTION, TransactionKind.IN_KIND_CONTRIBUTION})
    ie_for = totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_FOR})
    ie_against = totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST})

    roster = [
        {
            "name": c.name,
            "race": race(c),
            "party": c.party,
            "committee": committees.get(principal[c.id], "") if c.id in principal else "",
            "contributions_cents": contributions[c.id],
            "ie_for_cents": ie_for[c.id],
            "ie_against_cents": ie_against[c.id],
        }
        for c in sorted(candidates.values(), key=lambda c: (c.state, c.name))
    ]
    OUT.write_text(json.dumps(roster, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(roster)} candidates, {len(principal)} with a principal campaign committee.")


if __name__ == "__main__":
    main()
