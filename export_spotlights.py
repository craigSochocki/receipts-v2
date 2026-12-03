"""Export spotlight tables of candidate money as a data file for the site.

Run from the repo root:

    python3 export_spotlights.py

Reads the pinned candidate master and pas2 file through their
readers and writes docs/spotlights.json: the 2026 candidates
with the most committee money around them, in separate lists
per kind. Contributions, independent spending for, and
independent spending against are different acts; no list adds
them together, and the AIPAC list keeps the committee's own
money and earmarked money in separate columns.
"""

import json
import logging
from collections import defaultdict
from pathlib import Path

from fec.candidate import Candidate, Office
from fec.candidate_reader import read_candidates
from fec.committee import CommitteeId
from fec.files import FILES
from fec.labels import label
from fec.transaction import TransactionKind
from fec.transaction_reader import read_transactions

REPO_ROOT = Path(__file__).parent
CANDIDATES_PIN = REPO_ROOT / FILES["cn"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FILES["pas2"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "spotlights.json"

AIPAC = CommitteeId("C00797670")
UDP = CommitteeId("C00799031")


def race(candidate: Candidate) -> str:
    text = f"{candidate.state} {label(candidate.office)}"
    if candidate.office is Office.HOUSE and candidate.district:
        text += f" {candidate.district}"
    return text


def top(totals: dict, candidates: dict, limit: int) -> list:
    ranked = sorted(totals.items(), key=lambda item: (-item[1], candidates[item[0]].name))
    return ranked[:limit]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    transactions = [t for t in read_transactions(PAS2_PIN) if t.candidate_id in candidates]

    def totals_for(kinds: set, committee: CommitteeId | None = None) -> dict:
        totals = defaultdict(int)
        for t in transactions:
            if t.kind in kinds and (committee is None or t.committee_id == committee):
                totals[t.candidate_id] += t.amount_cents
        return totals

    def money_list(totals: dict, limit: int = 10) -> list:
        return [
            {"name": candidates[cid].name, "race": race(candidates[cid]), "total_cents": total}
            for cid, total in top(totals, candidates, limit)
        ]

    aipac_own, aipac_earmarked = defaultdict(int), defaultdict(int)
    for t in transactions:
        if t.committee_id == AIPAC and t.kind is TransactionKind.CONTRIBUTION:
            (aipac_earmarked if t.is_earmarked() else aipac_own)[t.candidate_id] += t.amount_cents
    aipac_ranked = sorted(
        set(aipac_own) | set(aipac_earmarked),
        key=lambda cid: (-(aipac_own[cid] + aipac_earmarked[cid]), candidates[cid].name),
    )[:10]

    udp_for = totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_FOR}, UDP)
    udp_against = totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST}, UDP)
    udp_ranked = sorted(
        set(udp_for) | set(udp_against),
        key=lambda cid: (-(udp_for[cid] + udp_against[cid]), candidates[cid].name),
    )

    spotlights = {
        "contributions": money_list(totals_for({TransactionKind.CONTRIBUTION, TransactionKind.IN_KIND_CONTRIBUTION})),
        "ie_for": money_list(totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_FOR})),
        "ie_against": money_list(totals_for({TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST})),
        "aipac": [
            {"name": candidates[cid].name, "race": race(candidates[cid]),
             "own_cents": aipac_own[cid], "earmarked_cents": aipac_earmarked[cid]}
            for cid in aipac_ranked
        ],
        "udp": [
            {"name": candidates[cid].name, "race": race(candidates[cid]),
             "for_cents": udp_for[cid], "against_cents": udp_against[cid]}
            for cid in udp_ranked
        ],
    }
    OUT.write_text(json.dumps(spotlights, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: spotlights over {len(candidates)} candidates running in 2026.")


if __name__ == "__main__":
    main()
