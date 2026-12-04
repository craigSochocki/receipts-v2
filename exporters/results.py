"""Export the general election outcomes, joined to the money.

Run from the repo root:

    python3 -m exporters.results

Reads the pinned candidate master and pas2 file and the pinned
general results file through their readers, and writes
docs/results.json: the five most paid off candidates with their
outcomes, the Senate winners, and the state of the join between
the results file and the roster.

The join is the matcher (MATCHER.md): hand-approved overrides,
then exact token matches, then scored matches behind a surname
gate, with uncertain pairs staged for review rather than
forced. The full state of the join — every scored match, the
staged queue, the unmatched rows grouped by race — is written
to the match report beside each results pin.

The pinned state primaries join the same way, and a paid-off
candidate the general never seated is graded by their primary
instead: the results page says how their run actually ended.
"""

import json
import logging
from collections import Counter
from pathlib import Path

from fec.candidate import CandidateId, Office
from fec.candidate_money import corporate_pac_totals, money_by_candidate
from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.files import FILES as FEC_FILES
from fec.labels import seat
from fec.transaction_reader import read_transactions
from results.files import FILES as RESULT_FILES
from results.files import PRIMARY_FILES
from results.match_overrides import MATCH_OVERRIDES
from results.matcher import Matching, match_results, parties_agree
from results.primary_reader import read_primary_results
from results.race import Race
from results.result import Result
from results.result_reader import read_results

REPO_ROOT = Path(__file__).parent.parent
CANDIDATES_PIN = REPO_ROOT / FEC_FILES["cn"].pinned_path(2026)
COMMITTEES_PIN = REPO_ROOT / FEC_FILES["cm"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FEC_FILES["pas2"].pinned_path(2026)
RESULTS_PIN = REPO_ROOT / RESULT_FILES["general"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "results.json"
REPORT = RESULTS_PIN.parent / "match-report.md"


def race_label(race: Race) -> str:
    if race.office is Office.SENATE:
        return f"{race.state.code} Senate"
    district = "AL" if race.district == "00" else race.district
    return f"{race.state.code}-{district}"


def write_report(matching: Matching, path: Path, heading: str) -> None:
    routes = Counter(match.route for match in matching.matches)
    lines = [
        f"# Match report: {heading}",
        "",
        "The join between the pinned general results and the roster, as the",
        "matcher currently stands. MATCHER.md is the design.",
        "",
        (
            f"Matched {len(matching.matches):,} of "
            f"{len(matching.matches) + len(matching.staged) + len(matching.unmatched):,} "
            f"ballot rows: {routes['exact']:,} exact, {routes['scored']:,} scored, "
            f"{routes['override']:,} by override."
        ),
        (
            f"Staged for review: {len(matching.staged):,}. "
            f"Unmatched: {len(matching.unmatched):,}."
        ),
        "",
        "## Scored matches",
        "",
        "Every match the scorer made, weakest first, so the least certain",
        "matches are the easiest to audit.",
        "",
    ]
    scored = sorted(
        (m for m in matching.matches if m.route == "scored"),
        key=lambda m: (m.score, m.result.name),
    )
    lines += [
        f"- {m.score:.3f} · {m.result.name} → {m.candidate.display_name} "
        f"({m.candidate.id.value}, {m.result.race.title})"
        for m in scored
    ]
    lines += [
        "",
        "## Staged for review",
        "",
        "The best candidate found for each row below, and why the match",
        "waits. Approving one adds it to results/match_overrides.py.",
        "",
    ]
    staged = sorted(matching.staged, key=lambda p: (-p.score, p.result.name))
    for p in staged:
        margin = f"{p.margin:.3f}" if p.margin is not None else "—"
        agreement = "parties agree" if parties_agree(p.result.party, p.candidate.party) else "parties disagree"
        lines.append(
            f"- {p.result.name} → {p.candidate.display_name} ({p.candidate.id.value}, "
            f"{p.result.race.title}) · score {p.score:.3f} · margin {margin} · "
            f"{agreement} · {p.reason}"
        )
    lines += [
        "",
        "## Unmatched ballot rows",
        "",
        "Rows that matched no filed candidate, grouped by race: the states'",
        "published write-ins, and ballot candidates who filed no 2026 FEC",
        "candidacy the matcher can see.",
        "",
    ]
    by_race: dict[Race, list[str]] = {}
    for result in matching.unmatched:
        by_race.setdefault(result.race, []).append(result.name)
    for race, names in sorted(by_race.items(), key=lambda kv: (-len(kv[1]), kv[0].title)):
        examples = ", ".join(names[:3])
        if len(names) > 3:
            examples += f", and {len(names) - 3:,} more"
        lines.append(f"- {race.title}: {len(names):,} · {examples}")
    path.write_text("\n".join(lines) + "\n")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    candidates = {c.id: c for c in read_candidates(CANDIDATES_PIN) if c.election_year == 2026}
    committees = {c.id: c for c in read_committees(COMMITTEES_PIN)}
    transactions = [t for t in read_transactions(PAS2_PIN) if t.candidate_id in candidates]
    money = money_by_candidate(transactions)
    corporate = corporate_pac_totals(transactions, committees)
    results = read_results(RESULTS_PIN)
    matching = match_results(results, candidates.values(), MATCH_OVERRIDES)
    matched = {m.candidate.id: m.result for m in matching.matches}
    matched_ids = {id(m.result): m.candidate.id.value for m in matching.matches}
    routes = Counter(match.route for match in matching.matches)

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

    primary_matched: dict[CandidateId, Result] = {}
    primary_winners: dict[str, Result] = {}
    primaries = []
    for state, primary_file in sorted(
        PRIMARY_FILES[2026].items(), key=lambda item: item[0].code
    ):
        state_results = read_primary_results(
            REPO_ROOT / primary_file.pinned_path(2026), state
        )
        state_matching = match_results(state_results, candidates.values(), MATCH_OVERRIDES)
        write_report(
            state_matching,
            (REPO_ROOT / primary_file.pinned_path(2026)).parent / "match-report.md",
            f"2026 {primary_file.title}",
        )
        for match in state_matching.matches:
            primary_matched[match.candidate.id] = match.result
        for result in state_results:
            if result.won:
                primary_winners[result.race.race_id] = result
        state_ids = {id(m.result): m.candidate.id.value for m in state_matching.matches}
        by_race: dict[Race, list] = {}
        for result in state_results:
            by_race.setdefault(result.race, []).append(result)
        primaries.append(
            {
                "state": state.code,
                "join": {
                    "ballot_rows": len(state_results),
                    "matched": len(state_matching.matches),
                    "staged": len(state_matching.staged),
                    "unmatched": len(state_matching.unmatched),
                },
                "races": [
                    {
                        "race_id": race.race_id,
                        "title": race.title,
                        "party": race.party.code if race.party else "",
                        "results": [
                            {
                                "name": result.name,
                                "candidate_id": state_ids.get(id(result)),
                                "votes": result.votes,
                                "won": result.won,
                            }
                            for result in race_results
                        ],
                    }
                    for race, race_results in sorted(
                        by_race.items(), key=lambda item: item[0].race_id
                    )
                ],
            }
        )

    def primary_grade(cid: CandidateId) -> dict | None:
        result = primary_matched.get(cid)
        if result is None:
            return None
        note = None
        if cid not in matched:
            title = result.race.title.replace(", ", " ")
            if result.won:
                note = (
                    f"{candidates[cid].display_name} won the {title} "
                    "but was not on the general election ballot."
                )
            else:
                winner = primary_winners[result.race.race_id]
                note = (
                    f"{candidates[cid].display_name} lost the {title} to "
                    f"{winner.name}, {winner.votes:,} to {result.votes:,}."
                )
        return {
            "title": result.race.title,
            "won": result.won,
            "votes": result.votes,
            "note": note,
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
            "primary": primary_grade(cid),
        }
        for cid in paid_ranked[:5]
    ]

    senate_winners = [
        {
            "name": result.name,
            "candidate_id": matched_ids.get(id(result)),
            "state": result.race.state.code,
            "party": result.party.code,
            "votes": result.votes,
        }
        for result in sorted(
            (r for r in results if r.race.office is Office.SENATE and r.won),
            key=lambda r: r.race.state.code,
        )
    ]

    races = {r.race for r in results}
    decided = {r.race for r in results if r.won}
    open_races = sorted({race_label(race) for race in races - decided})

    export = {
        "paid": paid,
        "marked": {
            "count": len(marked),
            "on_ballot": sum(1 for cid in marked if cid in matched),
            "won": sum(1 for cid in marked if cid in matched and matched[cid].won),
        },
        "join": {
            "ballot_rows": len(results),
            "matched": len(matching.matches),
            "override": routes["override"],
            "exact": routes["exact"],
            "scored": routes["scored"],
            "staged": len(matching.staged),
            "unmatched": len(matching.unmatched),
        },
        "preview": [
            {
                "name": result.name,
                "candidate_id": matched_ids.get(id(result)),
                "state": result.race.state.code,
                "seat": result.race.seat,
                "party": result.party.code,
                "votes": result.votes,
                "won": result.won,
                "status": result.race.status,
            }
            for result in results[:10]
        ],
        "senate_winners": senate_winners,
        "primaries": primaries,
        "races": {
            "senate": sum(1 for race in races if race.office is Office.SENATE),
            "house": sum(1 for race in races if race.office is Office.HOUSE),
            "open": open_races,
        },
    }
    OUT.write_text(json.dumps(export, indent=2) + "\n")
    write_report(matching, REPORT, "2026 general results")
    logging.info(
        f"Wrote {OUT.relative_to(REPO_ROOT)} and the match report: "
        f"{len(matching.matches)} of {len(results)} ballot rows matched, "
        f"{len(matching.staged)} staged, {len(matching.unmatched)} unmatched."
    )


if __name__ == "__main__":
    main()
