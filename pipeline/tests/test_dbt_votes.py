"""The votes skeleton: each chamber's roll calls staged from its own files and published as votes.json."""

import json
import shutil

from dbt_runner import build, copy_fixtures, query

ROLL_002 = "https://clerk.house.gov/evs/2026/roll002.xml"
SENATE_VOTE_3 = "https://www.senate.gov/legislative/LIS/roll_call_votes/vote1192/vote_119_2_00003.xml"


def votes(built) -> dict:
    [(body,)] = query(built, "select body from votes_screen where path = 'votes.json'")
    return json.loads(body)


def chamber(screen: dict, letter: str) -> list[dict]:
    return [line for line in screen["roll_calls"] if line["chamber"] == letter]


def test_roll_calls_come_newest_first_with_the_newest_date_as_filed_thru(built):
    screen = votes(built)
    assert [line["roll_number"] for line in chamber(screen, "H")] == [3, 2, 1]
    assert [line["roll_number"] for line in chamber(screen, "S")] == [3, 2, 1]
    assert screen["filed_thru"] == "2026-01-09"


def test_a_senate_roll_call_shows_its_document_and_title_where_the_house_shows_legis_num(built):
    [line] = [line for line in votes(built)["roll_calls"] if line["source_url"] == SENATE_VOTE_3]
    assert (line["legis_num"], line["description"]) == ("S. 9999", "Placeholder Amendment to S. 9999")
    assert (line["yea"], line["nay"], line["present"], line["not_voting"]) == (2, 1, 0, 1)
    assert [(tally["party"], tally["yea"], tally["nay"], tally["not_voting"]) for tally in line["by_party"]] == [
        ("D", 0, 1, 1), ("R", 1, 0, 0),
    ]


def test_a_roll_call_keeps_its_file_totals_and_splits_by_party(built):
    [line] = [line for line in votes(built)["roll_calls"] if line["source_url"] == ROLL_002]
    assert line == {
        "congress": 119,
        "session": 2,
        "chamber": "H",
        "roll_number": 2,
        "vote_date": "2026-01-07",
        "question": "On Passage",
        "result": "Passed",
        "legis_num": "H R 9999",
        "description": "Placeholder Act of 2026",
        "yea": 1,
        "nay": 1,
        "present": 0,
        "not_voting": 0,
        "by_party": [
            {"party": "D", "yea": 0, "nay": 1, "present": 0, "not_voting": 0},
            {"party": "R", "yea": 1, "nay": 0, "present": 0, "not_voting": 0},
        ],
        "source_url": ROLL_002,
    }


def test_aye_and_no_count_as_yea_and_nay_in_the_party_split(built):
    [line] = [line for line in chamber(votes(built), "H") if line["roll_number"] == 3]
    assert [(tally["party"], tally["yea"], tally["nay"]) for tally in line["by_party"]] == [("D", 0, 1), ("R", 1, 0)]


def test_a_roll_call_whose_members_do_not_add_up_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    roll.write_text(roll.read_text().replace("<yea-total>1</yea-total>", "<yea-total>3</yea-total>"))
    result = build(raw, tmp_path / "work")
    assert result.returncode != 0
    assert "assert_house_positions_match_totals" in result.stdout


def test_a_senate_roll_call_whose_senators_do_not_add_up_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00001.xml"
    vote.write_text(vote.read_text().replace("<nays>1</nays>", "<nays>2</nays>"))
    result = build(raw, tmp_path / "work")
    assert result.returncode != 0
    assert "assert_senate_positions_match_totals" in result.stdout


def test_the_vice_presidents_tie_breaking_vote_may_sit_in_the_count_without_a_senator_row(built):
    [line] = [line for line in votes(built)["roll_calls"] if line["source_url"] == SENATE_VOTE_3]
    assert line["yea"] == sum(tally["yea"] for tally in line["by_party"]) + 1


def test_a_cycle_with_no_roll_calls_yet_publishes_an_empty_list(tmp_path):
    raw = copy_fixtures(tmp_path)
    shutil.rmtree(raw / "2026" / "house_votes")
    shutil.rmtree(raw / "2026" / "senate_votes")
    work = tmp_path / "work"
    assert build(raw, work).returncode == 0
    assert votes(work) == {"schema": "votes/1", "filed_thru": None, "roll_calls": []}


def test_a_senators_vote_joins_to_their_bioguide_id_through_the_lis_id(built):
    rows = query(
        built,
        "select member_id, bioguide_id from int_vote_positions"
        " where chamber = 'S' and roll_number = 1 order by member_id",
    )
    assert rows == [("S901", "P000002"), ("S902", "P000003"), ("S903", "P000004")]


def test_a_former_members_house_vote_joins_through_the_historical_roster(built):
    [(bioguide_id,)] = query(
        built, "select bioguide_id from int_vote_positions where chamber = 'H' and roll_number = 2 and party = 'R'"
    )
    assert bioguide_id == "P000009"


def test_a_vote_whose_member_the_crosswalk_lacks_blocks_the_build_naming_the_roll_call(tmp_path):
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00002.xml"
    vote.write_text(vote.read_text().replace("<lis_member_id>S903</lis_member_id>", "<lis_member_id>S999</lis_member_id>"))
    work = tmp_path / "work"
    result = build(raw, work)
    assert result.returncode != 0
    assert "assert_vote_members_on_crosswalk" in result.stdout
