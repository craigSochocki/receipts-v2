"""Export the roster of candidates running in 2026 as a data file for the site.

Run from the repo root:

    python3 export_roster.py

Reads the pinned candidate master, committee master, linkage
file, and pas2 file through their readers and writes
docs/roster.json: one entry per candidate running in 2026, with
their party as filed, their principal campaign committee, and
the committee money around them. Names are shown as the
candidate presents them (Candidate.display_name); the name as
filed rides along as filed_name, because the page sorts the
roster by surname and searches both forms. Each entry also
carries the candidate's FEC ID and their principal committee's
ID, so the page can link a name to the FEC's own page for that
candidate or committee. Contributions, independent
spending for, and independent spending against are different
acts and stay in separate columns. Thirteen candidates have two
principal committees in the 2026 linkage rows, an earlier
registration and its successor; the roster names the most
recently registered one, because committee IDs are issued in
order.

The roster also marks AIPAC money, United Democracy Project
money, and corporate PAC money per candidate. The money itself
is totaled by fec.candidate_money, where the rules live.

Entries are sorted by the total committee money around the
candidate, contributions plus independent spending for and
against, largest first. The total is a sort key only and never
a displayed figure, because the three are different acts.
"""

import json
import logging
from pathlib import Path

from fec.candidate_money import corporate_pac_totals, money_by_candidate
from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.files import FILES
from fec.labels import race
from fec.linkage import principal_committees
from fec.linkage_reader import read_linkages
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
    committees = {c.id: c for c in read_committees(COMMITTEES_PIN)}

    principal = {
        candidate_id: committee_id
        for candidate_id, committee_id in principal_committees(
            read_linkages(LINKAGES_PIN), 2026
        ).items()
        if candidate_id in candidates
    }

    transactions = [t for t in read_transactions(PAS2_PIN) if t.candidate_id in candidates]
    money = money_by_candidate(transactions)
    corporate = corporate_pac_totals(transactions, committees)

    roster = [
        {
            "name": c.display_name,
            "filed_name": c.name,
            "candidate_id": c.id.value,
            "race": race(c),
            "state": c.state,
            "party": c.party,
            "committee": committees[principal[c.id]].name if c.id in principal and principal[c.id] in committees else "",
            "committee_id": principal[c.id].value if c.id in principal else "",
            "aipac_own_cents": money[c.id].aipac_own_cents,
            "aipac_earmarked_cents": money[c.id].aipac_earmarked_cents,
            "aipac_cents": money[c.id].aipac_cents,
            "udp_for_cents": money[c.id].udp_for_cents,
            "udp_against_cents": money[c.id].udp_against_cents,
            "corporate_pac_cents": corporate[c.id],
            "contributions_cents": money[c.id].contributions_cents,
            "ie_for_cents": money[c.id].ie_for_cents,
            "ie_against_cents": money[c.id].ie_against_cents,
        }
        for c in sorted(
            candidates.values(),
            key=lambda c: (-money[c.id].total_cents, c.name),
        )
    ]
    marked = sum(
        1
        for c in candidates.values()
        if money[c.id].aipac_cents > 0 or money[c.id].udp_for_cents > 0 or money[c.id].udp_against_cents > 0
    )
    with_corporate = sum(1 for c in candidates.values() if corporate[c.id] > 0)
    OUT.write_text(json.dumps(roster, indent=2) + "\n")
    logging.info(f"Wrote {OUT.relative_to(REPO_ROOT)}: {len(roster)} candidates, {len(principal)} with a principal campaign committee, {marked} with an AIPAC or UDP mark, {with_corporate} with corporate PAC money.")


if __name__ == "__main__":
    main()
