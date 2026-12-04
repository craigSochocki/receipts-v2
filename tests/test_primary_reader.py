import csv

from fec.candidate import Office, Party, State
from results.primary_reader import read_primary_results
from results.race import Stage
from results.result import Outcome

HEADER = ["county", "office", "district", "party", "candidate", "votes"]
ROWS = [
    ["Wayne", "U.S. Senate", "", "DEM", "Abdul El-Sayed", "100"],
    ["Oakland", "U.S. Senate", "", "DEM", "Abdul El-Sayed", "50"],
    ["Wayne", "U.S. Senate", "", "DEM", "Haley Stevens", "120"],
    ["Oakland", "U.S. Senate", "", "DEM", "Haley Stevens", "20"],
    ["Wayne", "U.S. House", "3", "REP", "Tom Barrett", "80"],
    ["Wayne", "U.S. House", "3", "REP", "Other Person", "30"],
    ["Wayne", "Governor", "", "DEM", "Not Federal", "999"],
]


def write_pin(tmp_path):
    path = tmp_path / "primary.csv"
    with path.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(ROWS)
    return path


def test_county_rows_aggregate_into_candidate_totals(tmp_path):
    results = read_primary_results(write_pin(tmp_path), State.MICHIGAN)
    by_name = {r.name: r for r in results}
    assert len(results) == 4  # the Governor row is not federal
    assert by_name["Abdul El-Sayed"].votes == 150
    assert by_name["Haley Stevens"].votes == 140


def test_the_winner_is_the_most_votes_and_the_race_is_a_primary(tmp_path):
    results = read_primary_results(write_pin(tmp_path), State.MICHIGAN)
    by_name = {r.name: r for r in results}
    senate = by_name["Abdul El-Sayed"].race
    assert by_name["Abdul El-Sayed"].outcome is Outcome.WON
    assert by_name["Haley Stevens"].outcome is Outcome.LOST
    assert senate.race_id == "SEN-MI-DEM"
    assert senate.stage is Stage.PRIMARY
    assert senate.party is Party.DEMOCRATIC
    assert senate.total_votes == 290
    assert by_name["Abdul El-Sayed"].share_pct is None


def test_a_house_race_pads_its_district_and_titles_itself(tmp_path):
    results = read_primary_results(write_pin(tmp_path), State.MICHIGAN)
    house = next(r for r in results if r.race.office is Office.HOUSE)
    assert house.race.race_id == "MI-03-REP"
    assert house.race.district == "03"
    assert house.race.title == "Michigan 3rd District, Republican primary"
