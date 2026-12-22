"""Export the general election outcomes, joined to the money.

Run from the repo root:

    python3 -m exporters.results

Reads the pinned candidate master and pas2 file and the pinned
general results file through their readers, and writes
docs/results.json: the results table, every candidate the
tracked money touched, ranked by their total benefit, with
their outcome, and the state primaries.

A candidate's total benefit is the money spent for them plus
the tracked spending against the opponents they faced, in the
general election and in any loaded primary (results/benefit.py
states the rule). Outcomes are graded from the general results,
then from a loaded primary, and otherwise inferred: with every
other race called, a candidate with no result lost before the
general election. A race the file shows headed to a runoff grades
its finalists as in a runoff and everyone else in it as lost, on
the first-round vote; once the runoff is counted the file lists
only its finalists, so the others are inferred.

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
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from fec.candidate import CandidateId
from fec.candidate_money import CONTRIBUTION_KINDS, UDP, corporate_pac_totals, money_by_candidate
from fec.candidate_reader import read_candidates
from fec.committee_reader import read_committees
from fec.expenditure import ElectionKind, Expenditure, Stance
from fec.expenditure_reader import read_expenditures
from fec.files import DIRECT_FILES
from fec.files import FILES as FEC_FILES
from fec.labels import seat
from fec.transaction import TransactionKind
from fec.transaction_reader import read_transactions
from results.benefit import opponent_benefit
from results.files import FILES as RESULT_FILES
from results.files import PRIMARY_FILES
from results.match_overrides import MATCH_OVERRIDES
from results.matcher import Matching, match_results, parties_agree
from results.primary_reader import read_primary_results
from results.race import Race, Stage
from results.result import Outcome, Result
from results.result_reader import read_results

REPO_ROOT = Path(__file__).parents[2]
CANDIDATES_PIN = REPO_ROOT / FEC_FILES["cn"].pinned_path(2026)
COMMITTEES_PIN = REPO_ROOT / FEC_FILES["cm"].pinned_path(2026)
PAS2_PIN = REPO_ROOT / FEC_FILES["pas2"].pinned_path(2026)
RESULTS_PIN = REPO_ROOT / RESULT_FILES["general"].pinned_path(2026)
OUT = REPO_ROOT / "docs" / "results.json"
REPORT = RESULTS_PIN.parent / "match-report.md"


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


def filed_stage(
    expenditure: Expenditure,
    general_ids: set[CandidateId],
    primary_ids: set[CandidateId],
) -> Stage | None:
    """The stage an expenditure counts toward: the election
    the spender filed it under. A row filed under neither a
    primary nor a general election counts toward the ballot
    its target appears on, and nowhere until that ballot is
    loaded."""
    if expenditure.election is ElectionKind.PRIMARY:
        return Stage.PRIMARY
    if expenditure.election is ElectionKind.GENERAL:
        return Stage.GENERAL
    if expenditure.candidate_id in general_ids:
        return Stage.GENERAL
    if expenditure.candidate_id in primary_ids:
        return Stage.PRIMARY
    return None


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
    general_by_race: dict[Race, list[Result]] = {}
    for result in results:
        general_by_race.setdefault(result.race, []).append(result)
    ballots: list[tuple[Stage, dict[CandidateId, int]]] = [
        (
            Stage.GENERAL,
            {m.candidate.id: m.result.votes or 0 for m in matching.matches if m.result.race is race},
        )
        for race in general_by_race
    ]

    def paid_total(cid: CandidateId) -> int:
        m = money[cid]
        return m.contributions_cents + m.ie_for_cents

    def took_tracked_money(cid: CandidateId) -> bool:
        m = money[cid]
        return m.aipac_cents > 0 or m.udp_for_cents > 0 or corporate[cid] > 0

    primary_matched: dict[CandidateId, Result] = {}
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
        state_ids = {id(m.result): m.candidate.id.value for m in state_matching.matches}
        by_race: dict[Race, list] = {}
        for result in state_results:
            by_race.setdefault(result.race, []).append(result)
        ballots.extend(
            (
                Stage.PRIMARY,
                {CandidateId(state_ids[id(r)]): r.votes or 0 for r in race_results if id(r) in state_ids},
            )
            for race_results in by_race.values()
        )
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

    expenditures = read_expenditures(REPO_ROOT / DIRECT_FILES["ie"].pinned_path(2026))
    udp_against: dict[CandidateId, dict[Stage, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    for expenditure in expenditures:
        if (
            expenditure.spender_id != UDP
            or expenditure.stance is not Stance.OPPOSE
            or expenditure.candidate_id is None
        ):
            continue
        stage = filed_stage(expenditure, set(matched), set(primary_matched))
        if stage is not None:
            udp_against[expenditure.candidate_id][stage] += expenditure.amount_cents
    benefit = opponent_benefit(udp_against, ballots)

    given: dict[CandidateId, dict] = defaultdict(lambda: defaultdict(int))
    for transaction in transactions:
        if transaction.candidate_id is not None and (
            transaction.kind in CONTRIBUTION_KINDS
            or transaction.kind is TransactionKind.INDEPENDENT_EXPENDITURE_FOR
        ):
            given[transaction.candidate_id][transaction.committee_id] += (
                transaction.amount_cents
            )

    def top_contributor(cid: CandidateId) -> dict | None:
        theirs = given.get(cid)
        if not theirs:
            return None
        committee_id, cents = max(theirs.items(), key=lambda item: item[1])
        if cents <= 0:
            return None
        committee = committees.get(committee_id)
        return {
            "name": committee.name if committee else committee_id.value,
            "cents": cents,
        }

    def share_of(result: Result) -> str | None:
        if result.share_pct is not None:
            return str(result.share_pct)
        if result.votes is None or not result.race.total_votes:
            return None
        share = Decimal(result.votes) * 100 / Decimal(result.race.total_votes)
        return str(share.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    def grade(cid: CandidateId) -> dict:
        result = matched.get(cid)
        if result is not None:
            if result.outcome is not Outcome.NOT_FINAL:
                return {"won": result.won, "inferred": False, "runoff": False,
                        "share_pct": share_of(result)}
            if result.reason.startswith("runoff"):
                finalists = sorted(
                    general_by_race[result.race],
                    key=lambda r: -(r.votes or 0),
                )[:2]
                if result in finalists:
                    return {"won": None, "inferred": False, "runoff": True,
                            "share_pct": share_of(result)}
            return {"won": False, "inferred": False, "runoff": False,
                    "share_pct": share_of(result)}
        primary = primary_matched.get(cid)
        if primary is not None:
            return {"won": primary.won, "inferred": False, "runoff": False,
                    "share_pct": share_of(primary)}
        return {"won": False, "inferred": True, "runoff": False,
                "share_pct": None}

    def total_benefit(cid: CandidateId) -> int:
        return paid_total(cid) + sum(benefit.get(cid, {}).values())

    table_ids = [
        cid for cid in money
        if (took_tracked_money(cid) or benefit.get(cid)) and total_benefit(cid) > 0
    ]
    table_ranked = sorted(
        table_ids, key=lambda cid: (-total_benefit(cid), candidates[cid].name)
    )

    def table_row(cid: CandidateId) -> dict:
        theirs = benefit.get(cid, {})
        opponents = sorted(theirs.items(), key=lambda item: -item[1])
        return {
            "name": candidates[cid].display_name,
            "candidate_id": cid.value,
            "party": candidates[cid].party.code,
            "state": candidates[cid].state.code,
            "seat": seat(candidates[cid]),
            **grade(cid),
            "aipac_cents": money[cid].aipac_cents,
            "udp_for_cents": money[cid].udp_for_cents,
            "udp_against_cents": money[cid].udp_against_cents,
            "corporate_pac_cents": corporate[cid],
            "contributions_cents": money[cid].contributions_cents,
            "ie_for_cents": money[cid].ie_for_cents,
            "ie_against_cents": money[cid].ie_against_cents,
            "total_cents": total_benefit(cid),
            "benefit_cents": sum(theirs.values()),
            "benefit_opponents": [
                candidates[opponent].display_name for opponent, _ in opponents
            ],
            "benefit_only": not took_tracked_money(cid),
            "top_contributor": top_contributor(cid),
        }

    export = {
        "table": [table_row(cid) for cid in table_ranked],
        "primaries": primaries,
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
