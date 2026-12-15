"""Match ballot results to the candidates who filed for the seat.

The results file names people as they appeared on the ballot;
the roster names them as they filed. MATCHER.md is the design
this implements: overrides first, then exact token matches,
then scored matches behind a surname gate, with anything
uncertain staged for review rather than force-matched.

The caller passes one cycle's candidates. The match is
derived data: nothing here writes anywhere.
"""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from difflib import SequenceMatcher

from fec.candidate import Candidate, Office, Party
from results.race import Race
from results.result import Result

# Calibrated Dec 4, 2026 against the 2026 general pin: the
# pairs the exact join proves score 1.0 in 739 of 744 cases.
# Craig's review of the first staged queue then found nearly
# all of it was matches the scorer undervalued — diminutives,
# middle names one side omits, and clear winners scored under
# the line — so the floor below matches a decent score when
# no rival is close, and the scorer canonicalizes diminutives
# and treats a subset of given names as a full match.
MATCH_THRESHOLD = 0.85
MATCH_MARGIN = 0.05
MATCH_FLOOR = 0.70
CLEAR_MARGIN = 0.15

SUFFIXES = {"JR", "SR", "II", "III", "IV"}

# Diminutives, canonicalized to the formal name before scoring:
# filings carry the formal name, ballots the nickname, so the
# nickname is what gets rewritten.
# Every entry is attested by a real pair in the 2026 data —
# the staged queue the table was mined from — and an entry is
# added only when a new case in the data demands it.
DIMINUTIVES = {
    "AMI": "AMERISH",
    "BETH": "ELIZABETH",
    "BILL": "WILLIAM",
    "BOB": "ROBERT",
    "BRAD": "BRADLEY",
    "CHUCK": "CHARLES",
    "CHRIS": "CHRISTOPHER",
    "DAN": "DANIEL",
    "DAVE": "DAVID",
    "DOUG": "DOUGLAS",
    "ED": "EDWARD",
    "GIL": "GILBERT",
    "GREG": "GREGORY",
    "JACK": "JOHN",
    "JEFF": "JEFFREY",
    "JIM": "JAMES",
    "JOE": "JOSEPH",
    "JOSH": "JOSHUA",
    "MATT": "MATTHEW",
    "MIKE": "MICHAEL",
    "MITCH": "MITCHELL",
    "NICK": "NICHOLAS",
    "PAT": "PATRICK",
    "RICK": "RICHARD",
    "RO": "ROHIT",
    "SAM": "SAMUEL",
    "STEVE": "STEPHEN",
    "TIM": "TIMOTHY",
    "TOM": "THOMAS",
}


def canonical(token: str) -> str:
    return DIMINUTIVES.get(token, token)


@dataclass(frozen=True)
class Match:
    result: Result
    candidate: Candidate
    route: str  # "override", "exact", or "scored"
    score: float


@dataclass(frozen=True)
class Proposal:
    """A staged match: the best candidate found, and why it waits."""

    result: Result
    candidate: Candidate
    score: float
    margin: float | None  # the gap to the runner-up, when there is one
    reason: str


@dataclass(frozen=True)
class Matching:
    matches: list[Match]
    staged: list[Proposal]
    unmatched: list[Result]  # no candidate in the pool shares the surname


def unaccented(name: str) -> str:
    """Barragán on the ballot is BARRAGAN in FEC's file: drop accents before comparing."""
    return "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))


def exact_tokens(name: str) -> frozenset[str]:
    """The token rule the exact join has always used, on unaccented names."""
    return frozenset(unaccented(name).lower().replace(".", "").replace(",", "").split())


def scored_tokens(name: str) -> list[str]:
    return re.findall(r"[A-Z0-9]+", unaccented(name).upper().replace("'", ""))


def split_name(tokens: list[str]) -> tuple[list[str], str]:
    """Given-name tokens and the surname: the last token, once a
    generational suffix is set aside."""
    if tokens and tokens[-1] in SUFFIXES and len(tokens) > 2:
        tokens = tokens[:-1]
    return tokens[:-1], tokens[-1] if tokens else ""


def given_forms(name: str) -> list[list[str]]:
    """The given-name forms a ballot name offers for scoring: as
    printed, without its quoted nickname, and the nickname alone."""
    given, _ = split_name(scored_tokens(name))
    given = [token for token in given if len(token) > 1 and token not in SUFFIXES]
    forms = [given]
    quoted = re.findall(r'["\u201c]([^"\u201d]+)["\u201d]', name)
    if quoted:
        nicknames = [token for span in quoted for token in scored_tokens(span)]
        forms.append([token for token in given if token not in nicknames])
        forms.append(nicknames)
    return [[canonical(token) for token in form] for form in forms]


def given_score(ballot_name: str, candidate: Candidate) -> float:
    given, _ = split_name(scored_tokens(candidate.display_name))
    theirs_tokens = [
        canonical(t) for t in given if len(t) > 1 and t not in SUFFIXES
    ]
    theirs = " ".join(theirs_tokens)
    forms = given_forms(ballot_name)
    if forms[0] and theirs_tokens and (
        set(forms[0]) <= set(theirs_tokens) or set(theirs_tokens) <= set(forms[0])
    ):
        return 1.0  # one side simply omits a middle name the other carries
    scores = [SequenceMatcher(None, " ".join(form), theirs).ratio() for form in forms]
    if forms[0] and theirs_tokens:
        scores.append(SequenceMatcher(None, forms[0][0], theirs_tokens[0]).ratio())
    return max(scores)


def surname(name: str) -> str:
    return split_name(scored_tokens(name))[1]


def parties_agree(ballot: Party, filed: Party) -> bool:
    """A disagreement needs two different named parties. Other
    and Unknown state no party at all, so they cannot disagree:
    the results file prints Other for independents and minor
    parties whose filings name one, and the filing's tail codes
    fold to Other on the other side."""
    if ballot is filed or Party.OTHER in (ballot, filed) or Party.UNKNOWN in (ballot, filed):
        return True
    return {ballot, filed} == {Party.DEMOCRATIC, Party.DEMOCRATIC_FARMER_LABOR}


def pool_key(state, office, district) -> tuple:
    # A Senate race is statewide: the candidate file leaves its
    # district blank as often as it files 00, so the seat's
    # district cannot key a Senate pool.
    return (state, office, "00" if office is Office.SENATE else district)


def match_results(
    results: Iterable[Result],
    candidates: Iterable[Candidate],
    overrides: Mapping[tuple[str, str], str] | None = None,
) -> Matching:
    overrides = overrides or {}
    pools: dict[tuple, list[Candidate]] = {}
    for candidate in candidates:
        key = pool_key(candidate.state, candidate.office, candidate.district)
        pools.setdefault(key, []).append(candidate)

    by_race: dict[Race, list[Result]] = {}
    for result in results:
        by_race.setdefault(result.race, []).append(result)

    matches: list[Match] = []
    staged: list[Proposal] = []
    unmatched: list[Result] = []
    for race, rows in by_race.items():
        pool = pools.get(pool_key(race.state, race.office, race.district), [])
        m, s, u = match_race(rows, pool, overrides)
        matches += m
        staged += s
        unmatched += u
    return Matching(matches, staged, unmatched)


def match_race(
    rows: list[Result],
    pool: list[Candidate],
    overrides: Mapping[tuple[str, str], str],
) -> tuple[list[Match], list[Proposal], list[Result]]:
    matches: list[Match] = []
    claimed: set[int] = set()  # indexes into pool
    waiting: list[Result] = []

    def claim(result: Result, index: int, route: str, score: float) -> None:
        claimed.add(index)
        matches.append(Match(result, pool[index], route, score))

    for result in rows:
        override = overrides.get((result.race.race_id, result.name))
        index = next(
            (i for i, c in enumerate(pool) if override and c.id.value == override), None
        )
        if index is not None and index not in claimed:
            claim(result, index, "override", 1.0)
        else:
            waiting.append(result)

    still: list[Result] = []
    for result in waiting:
        tokens = exact_tokens(result.name)
        index = next(
            (
                i
                for i, c in enumerate(pool)
                if i not in claimed
                and parties_agree(result.party, c.party)
                and tokens in (exact_tokens(c.display_name), exact_tokens(c.name))
            ),
            None,
        )
        if index is not None:
            claim(result, index, "exact", 1.0)
        else:
            still.append(result)

    scored: list[tuple[float, Result, int, float | None]] = []
    for result in still:
        ranked = ranked_pairs(result, pool, claimed)
        if ranked:
            score, index, margin = ranked[0]
            scored.append((score, result, index, margin))
    scored.sort(key=lambda entry: -entry[0])
    for score, result, index, margin in scored:
        if index in claimed:
            continue
        if not parties_agree(result.party, pool[index].party):
            continue
        if score >= MATCH_THRESHOLD:
            clear = margin is None or margin >= MATCH_MARGIN
        else:
            clear = score >= MATCH_FLOOR and (margin is None or margin >= CLEAR_MARGIN)
        if not clear:
            continue
        claim(result, index, "scored", score)
    matched_ids = {id(match.result) for match in matches}
    staged: list[Proposal] = []
    unmatched: list[Result] = []
    for result in still:
        if id(result) in matched_ids:
            continue
        ranked = ranked_pairs(result, pool, claimed=set())
        if not ranked:
            unmatched.append(result)
            continue
        score, index, margin = ranked[0]
        candidate = pool[index]
        needed = MATCH_MARGIN if score >= MATCH_THRESHOLD else CLEAR_MARGIN
        if not parties_agree(result.party, candidate.party):
            reason = "party disagreement"
        elif score < MATCH_FLOOR:
            reason = "score below threshold"
        elif margin is not None and margin < needed:
            reason = "runner-up too close"
        else:
            reason = "the best candidate was claimed by another ballot row"
        staged.append(Proposal(result, candidate, score, margin, reason))
    return matches, staged, unmatched


def ranked_pairs(
    result: Result, pool: list[Candidate], claimed: set[int]
) -> list[tuple[float, int, float | None]]:
    """The pool's surname-sharing candidates, best score first,
    each with its margin over the next score down."""
    ballot_surname = surname(result.name)
    scored = [
        (given_score(result.name, candidate), i)
        for i, candidate in enumerate(pool)
        if i not in claimed and surname(candidate.display_name) == ballot_surname
    ]
    scored.sort(key=lambda pair: -pair[0])
    return [
        (score, i, score - scored[n + 1][0] if n + 1 < len(scored) else None)
        for n, (score, i) in enumerate(scored)
    ]
