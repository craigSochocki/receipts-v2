"""Call the Map's House and Senate results, matched to FEC candidates in the pipeline."""

from datetime import datetime
from decimal import Decimal

from dbt_runner import FIXTURES, query

from fec.candidate_reader import read_candidates
from results.match_overrides import MATCH_OVERRIDES
from results.matcher import match_results
from results.result_reader import read_results

RACES = FIXTURES / "2026" / "callthemap" / "races.csv"
CANDIDATES = FIXTURES / "2026" / "cn" / "cn.txt"


def test_the_pipeline_matches_as_the_exporter_does(built):
    candidates = [c for c in read_candidates(CANDIDATES) if c.election_year == 2026]
    matching = match_results(read_results(RACES), candidates, MATCH_OVERRIDES)
    expected = {(m.result.race.race_id, m.result.name, m.candidate.id.value, m.route) for m in matching.matches}
    expected |= {(r.race.race_id, r.name, None, None) for r in matching.unmatched}
    expected |= {(p.result.race.race_id, p.result.name, None, None) for p in matching.staged}

    rows = query(built, "select race_id, ballot_name, candidate_id, match_route from race_results")

    assert set(rows) == expected
    assert len(rows) == len(expected)


def test_each_route_reaches_its_candidate(built):
    rows = query(built, "select ballot_name, candidate_id, match_route from race_results order by ballot_name")
    assert rows == [
        ("Alex Placeholder", "H6XX01001", "exact"),
        ("Blair J. Placeholder", "H6XX02002", "scored"),
        ("Brad Finstad", None, None),
        ("Casey Placeholder", "H6XX03003", "exact"),
        ("Doc Kovaly", "H6MI02257", "override"),
        ("Drew Placeholder", "S6XX00001", "exact"),
        ("Evan Placeholder", None, None),
        ("Jake Johnson", None, None),
        ("Sam Nobody", None, None),
    ]


def test_a_row_carries_the_race_and_its_source(built):
    rows = query(
        built,
        "select race_id, chamber, state, district, party, votes, share_pct, outcome, status, reason,"
        " called_utc, source, source_url from race_results where ballot_name = 'Alex Placeholder'",
    )
    assert rows == [
        (
            "MI-01",
            "H",
            "MI",
            "01",
            "DEM",
            6000,
            Decimal("60.00"),
            "won",
            "final",
            "",
            datetime(2026, 11, 4, 3, 12),
            "Placeholder Secretary of State",
            "https://example.org/placeholder-results",
        )
    ]


def test_a_senate_race_is_district_00_and_only_congress_is_kept(built):
    assert query(built, "select distinct race_id, chamber, district from race_results where chamber = 'S'") == [
        ("SEN-MI", "S", "00")
    ]
    assert query(built, "select count(*) from race_results where race_id = 'AG-MI'") == [(0,)]


def test_a_hand_call_decides_a_race_the_file_still_counts(built):
    rows = query(
        built,
        "select ballot_name, votes, outcome, status, reason from race_results"
        " where race_id = 'MN-01' order by ballot_name",
    )
    assert rows == [
        ("Brad Finstad", 162837, "lost", "called", ""),
        ("Jake Johnson", 163154, "won", "called", ""),
    ]


def test_winners_with_no_candidate_are_listed_for_the_run_log(built):
    assert query(built, "select race_id, ballot_name from race_results_unmatched_winners order by race_id") == [
        ("MI-03", "Sam Nobody"),
        ("MN-01", "Jake Johnson"),
    ]
