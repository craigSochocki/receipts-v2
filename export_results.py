"""Export the general election outcomes, joined to the money.

Run from the repo root:

    python3 export_results.py

Reads the pinned candidate master and pas2 file and the pinned
general results file through their readers, and writes
docs/results.json: the five most paid off candidates with their
outcomes, the Senate winners, and the state of the name join
between the results file and the roster.

The join matches a ballot row to a candidate on state, seat,
and the name's word set, against both the display name and the
name as filed. It is exact, so it understates: ballot rows that
carry a middle initial, a quoted nickname, or a short form of a
name (Tom for Thomas) do not match yet, and the export reports
how many rows matched rather than hiding the gap. Write-in rows
published by the states match nothing, by design: they are not
candidates.
"""

import json
import logging
from pathlib import Path

from fec.candidate import Candidate, CandidateId, Office, State
from fec.candidate_money import corporate_pac_totals, money_by_candidate
from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.files import FILES as FEC_FILES
from fec.labels import seat
from fec.transaction_reader import read_transactions
from results.files import FILES as RESULT_FILES
from results.result import Result
from results.result_reader import read_results

REPO_ROOT = Path(__file__).parent
CANDIDATES_PIN = REPO_ROOT / FEC_FILES["cn"].pinned_path(2026)
COMMITTEES_PIN = REPO_ROOT / FEC_FILES["cm"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FEC_FILES["pas2"].pinned_path(2026)
RESULTS_PIN = REPO_ROOT / RESULT_FILES["general"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "results.json"

def name_tokens(name: str) -> frozenset[str]:
    return frozenset(name.lower().replace(".", "").replace(",", "").split())


def candidate_index(
    candidates: dict[CandidateId, Candidate],
) -> dict[tuple[State, str, frozenset[str]], CandidateId]:
    index: dict[tuple[State, str, frozenset[str]], CandidateId] = {}
    for candidate in candidates.values():
        for name in (candidate.display_name, candidate.name):
            if name:
                key = (candidate.state, seat(candidate), name_tokens(name))
                index.setdefault(key, candidate.id)
    return index


def match_results(
    results: list[Result],
    index: dict[tuple[State, str, frozenset[str]], CandidateId],
) -> tuple[dict[CandidateId, Result], int]:
    matched: dict[CandidateId, Result] = {}
    matched_rows = 0
    for result in results:
        key = (result.state, seat_label(result), name_tokens(result.name))
        if key in index:
            matched[index[key]] = result
            matched_rows += 1
    return matched, matched_rows


def seat_label(result: Result) -> str:
    if result.office is Office.SENATE:
        return "Senate"
    return f"House {result.district}"


def race_label(result: Result) -> str:
    if result.office is Office.SENATE:
        return f"{result.state.code} Senate"
    district = "AL" if result.district == "00" else result.district
    return f"{result.state.code}-{district}"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    committees = {c.id: c for c in read_committees(COMMITTEES_PIN)}
    transactions = [t for t in read_transactions(PAS2_PIN) if t.candidate_id in candidates]
    money = money_by_candidate(transactions)
    corporate = corporate_pac_totals(transactions, committees)
    results = read_results(RESULTS_PIN)
    matched, matched_rows = match_results(results, candidate_index(candidates))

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
    marked = [cid for cid in money if took_tracked_money(cid)]

    def outcome(cid: CandidateId) -> dict:
        result = matched.get(cid)
        return {
            "won": result.won if result else None,
            "votes": result.votes if result else None,
        }

    paid = [
        {
            "name": candidates[cid].display_name,
            "candidate_id": cid.value,
            "party": candidates[cid].party.code,
            "state": candidates[cid].state.code,
            "seat": seat(candidates[cid]),
            "contributions_cents": money[cid].contributions_cents,
            "ie_for_cents": money[cid].ie_for_cents,
            "paid_cents": paid_total(cid),
            **outcome(cid),
        }
        for cid in paid_ranked[:5]
    ]

    senate_winners = [
        {
            "name": result.name,
            "state": result.state.code,
            "party": result.party.code,
            "votes": result.votes,
        }
        for result in sorted(
            (r for r in results if r.office is Office.SENATE and r.won),
            key=lambda r: r.state.code,
        )
    ]

    races = {(r.state, seat_label(r)) for r in results}
    decided = {(r.state, seat_label(r)) for r in results if r.won}
    open_races = sorted(
        {race_label(r) for r in results if (r.state, seat_label(r)) not in decided}
    )

    export = {
        "paid": paid,
        "marked": {
            "count": len(marked),
            "on_ballot": sum(1 for cid in marked if cid in matched),
            "won": sum(1 for cid in marked if cid in matched and matched[cid].won),
        },
        "join": {"ballot_rows": len(results), "matched": matched_rows},
        "preview": [
            {
                "name": result.name,
                "state": result.state.code,
                "seat": seat_label(result),
                "party": result.party.code,
                "votes": result.votes,
                "won": result.won,
                "status": result.status,
            }
            for result in results[:10]
        ],
        "senate_winners": senate_winners,
        "races": {
            "senate": sum(1 for _, s in races if s == "Senate"),
            "house": sum(1 for _, s in races if s != "Senate"),
            "open": open_races,
        },
    }
    OUT.write_text(json.dumps(export, indent=2) + "\n")
    logging.info(
        f"Wrote {OUT.relative_to(REPO_ROOT)}: {matched_rows} of {len(results)} "
        "ballot rows matched to the roster."
    )


if __name__ == "__main__":
    main()
