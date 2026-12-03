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

The roster also marks two committees, under rules Craig set on
Dec 3, 2026. The AIPAC figure is AIPAC's own contributions, net
as filed, plus earmarks transmitted through AIPAC to the
candidate; rows voiding an earmark are refunds to the donor,
never receipts, and never subtract. The UDP figures are the
United Democracy Project's independent spending for and against
the candidate; spending against an opponent is credited to no
one, because the filings cannot say whom it was meant to help.
The Corporate PAC figure is contributions and in-kind
contributions from corporate PACs, meaning committees of a PAC
type whose connected organization the master file codes as a
corporation or a corporation without capital stock, net as
filed.

Entries are sorted by the total committee money around the
candidate, contributions plus independent spending for and
against, largest first. The total is a sort key only and never
a displayed figure, because the three are different acts.
"""

import json
import logging
from collections import defaultdict
from pathlib import Path

from fec.candidate_reader import read_candidates
from fec.committee import CommitteeId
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

AIPAC = CommitteeId("C00797670")
UDP = CommitteeId("C00799031")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    committees = {c.id: c for c in read_committees(COMMITTEES_PIN)}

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

    aipac_own, aipac_earmarked = defaultdict(int), defaultdict(int)
    udp_for, udp_against = defaultdict(int), defaultdict(int)
    corporate = defaultdict(int)
    for t in transactions:
        if t.candidate_id not in candidates:
            continue
        if (
            t.kind in (TransactionKind.CONTRIBUTION, TransactionKind.IN_KIND_CONTRIBUTION)
            and t.committee_id in committees
            and committees[t.committee_id].is_corporate_pac()
        ):
            corporate[t.candidate_id] += t.amount_cents
        if t.committee_id == AIPAC and t.kind is TransactionKind.CONTRIBUTION:
            if t.is_earmarked():
                if t.amount_cents > 0:
                    aipac_earmarked[t.candidate_id] += t.amount_cents
            else:
                aipac_own[t.candidate_id] += t.amount_cents
        if t.committee_id == UDP:
            if t.kind is TransactionKind.INDEPENDENT_EXPENDITURE_FOR:
                udp_for[t.candidate_id] += t.amount_cents
            elif t.kind is TransactionKind.INDEPENDENT_EXPENDITURE_AGAINST:
                udp_against[t.candidate_id] += t.amount_cents

    roster = [
        {
            "name": c.name,
            "race": race(c),
            "party": c.party,
            "committee": committees[principal[c.id]].name if c.id in principal and principal[c.id] in committees else "",
            "aipac_own_cents": aipac_own[c.id],
            "aipac_earmarked_cents": aipac_earmarked[c.id],
            "aipac_cents": aipac_own[c.id] + aipac_earmarked[c.id],
            "udp_for_cents": udp_for[c.id],
            "udp_against_cents": udp_against[c.id],
            "corporate_pac_cents": corporate[c.id],
            "contributions_cents": contributions[c.id],
            "ie_for_cents": ie_for[c.id],
            "ie_against_cents": ie_against[c.id],
        }
        for c in sorted(
            candidates.values(),
            key=lambda c: (-(contributions[c.id] + ie_for[c.id] + ie_against[c.id]), c.name),
        )
    ]
    marked = sum(1 for r in roster if r["aipac_cents"] > 0 or r["udp_for_cents"] > 0 or r["udp_against_cents"] > 0)
    with_corporate = sum(1 for r in roster if r["corporate_pac_cents"] > 0)
    OUT.write_text(json.dumps(roster, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(roster)} candidates, {len(principal)} with a principal campaign committee, {marked} with an AIPAC or UDP mark, {with_corporate} with corporate PAC money.")


if __name__ == "__main__":
    main()
