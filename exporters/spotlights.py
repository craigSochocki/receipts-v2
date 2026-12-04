"""Export spotlight tables of candidate money as a data file for the site.

Run from the repo root:

    python3 -m exporters.spotlights

Reads the pinned candidate master and pas2 file through their
readers and writes docs/spotlights.json: the 2026 candidates
with the most committee money around them, in separate lists
per kind, plus a counts entry giving the number of candidates
with money in each list. Contributions, independent spending for, and
independent spending against are different acts; the per-kind
lists never add them together, and the AIPAC list keeps the
committee's own money and earmarked money in separate
columns. The one exception is the paid list, Craig's call on
December 3: contributions plus independent spending for, the
money paid to and for a candidate, with both parts kept as
separate fields on every row so the total never hides its
makeup. Only candidates who took at least one of the three
tracked kinds are eligible for the paid list: a most paid off
list does not feature candidates who took none of them. The
money itself is totaled by fec.candidate_money, where the
rules live.
"""

import json
import logging
from pathlib import Path

from fec.candidate import CandidateId
from fec.candidate_money import UDP, corporate_pac_totals, money_by_candidate
from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.files import FILES
from fec.labels import seat
from fec.transaction_reader import read_transactions

REPO_ROOT = Path(__file__).parent.parent
CANDIDATES_PIN = REPO_ROOT / FILES["cn"].pinned_path(2026)
COMMITTEES_PIN = REPO_ROOT / FILES["cm"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FILES["pas2"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "spotlights.json"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    committees = {c.id: c for c in read_committees(COMMITTEES_PIN)}
    transactions = [t for t in read_transactions(PAS2_PIN) if t.candidate_id in candidates]
    money = money_by_candidate(transactions)
    corporate = corporate_pac_totals(transactions, committees)

    def top(field: str, limit: int = 10) -> list[CandidateId]:
        ranked = sorted(
            (cid for cid in money if getattr(money[cid], field) != 0),
            key=lambda cid: (-getattr(money[cid], field), candidates[cid].name),
        )
        return ranked[:limit]

    def row(cid: CandidateId) -> dict:
        m = money[cid]
        return {
            "name": candidates[cid].display_name, "candidate_id": cid.value,
            "party": candidates[cid].party.code,
            "state": candidates[cid].state.code, "seat": seat(candidates[cid]),
            "aipac_cents": m.aipac_cents,
            "udp_for_cents": m.udp_for_cents,
            "udp_against_cents": m.udp_against_cents,
            "corporate_pac_cents": corporate[cid],
            "contributions_cents": m.contributions_cents,
            "ie_for_cents": m.ie_for_cents,
            "ie_against_cents": m.ie_against_cents,
        }

    def money_list(field: str) -> list:
        return [
            {**row(cid), "total_cents": getattr(money[cid], field)}
            for cid in top(field)
        ]

    udp_pool = {
        t.candidate_id
        for t in transactions
        if t.candidate_id is not None
        and t.committee_id == UDP
        and t.is_independent_expenditure()
    }
    udp_ranked = sorted(
        udp_pool,
        key=lambda cid: (-(money[cid].udp_for_cents + money[cid].udp_against_cents),
                         candidates[cid].name),
    )

    def paid_total(cid: CandidateId) -> int:
        m = money[cid]
        return m.contributions_cents + m.ie_for_cents

    def took_tracked_money(cid: CandidateId) -> bool:
        m = money[cid]
        return m.aipac_cents > 0 or m.udp_for_cents > 0 or corporate[cid] > 0

    paid_ranked = sorted(
        (cid for cid in money if paid_total(cid) != 0 and took_tracked_money(cid)),
        key=lambda cid: (-paid_total(cid), candidates[cid].name),
    )

    spotlights = {
        "contributions": money_list("contributions_cents"),
        "ie_for": money_list("ie_for_cents"),
        "ie_against": money_list("ie_against_cents"),
        "aipac": [
            {**row(cid),
             "own_cents": money[cid].aipac_own_cents,
             "earmarked_cents": money[cid].aipac_earmarked_cents}
            for cid in top("aipac_cents")
        ],
        "udp": [
            {**row(cid),
             "for_cents": money[cid].udp_for_cents,
             "against_cents": money[cid].udp_against_cents}
            for cid in udp_ranked
        ],
        "paid": [
            {**row(cid), "paid_cents": paid_total(cid)} for cid in paid_ranked[:5]
        ],
        "paid_total_cents": sum(paid_total(cid) for cid in paid_ranked),
        "counts": {
            "contributions": sum(1 for m in money.values() if m.contributions_cents > 0),
            "ie_for": sum(1 for m in money.values() if m.ie_for_cents > 0),
            "ie_against": sum(1 for m in money.values() if m.ie_against_cents > 0),
            "aipac": sum(1 for m in money.values() if m.aipac_cents > 0),
            "udp": len(udp_ranked),
            "paid": len(paid_ranked),
        },
    }
    OUT.write_text(json.dumps(spotlights, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: spotlights over {len(candidates)} candidates running in 2026.")


if __name__ == "__main__":
    main()
