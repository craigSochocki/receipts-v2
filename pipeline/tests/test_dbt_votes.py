"""The votes skeleton: each chamber's roll calls staged from its own files and published as votes.json."""

import json
import shutil

from dbt_runner import build, copy_fixtures, query

ROLL_002 = "https://clerk.house.gov/evs/2026/roll002.xml"
SENATE_VOTE_3 = (
    "https://www.senate.gov/legislative/LIS/roll_call_votes/vote1192/vote_119_2_00003.xml"
)


# The tables these tests read and the checks they expect to fail; their builds make only these and what feeds them.
READS = (
    "+votes_screen",
    "+int_vote_positions",
    "+votes",
    "+roll_calls",
    "+assert_house_positions_match_totals",
    "+assert_senate_positions_match_totals",
    "+assert_vote_members_on_crosswalk",
    "+assert_vote_positions_recognized",
)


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
    assert (line["legis_num"], line["description"]) == (
        "S. 9999",
        "Placeholder Amendment to S. 9999",
    )
    assert (line["yea"], line["nay"], line["present"], line["not_voting"]) == (2, 1, 0, 1)
    assert [
        (tally["party"], tally["yea"], tally["nay"], tally["not_voting"])
        for tally in line["by_party"]
    ] == [
        ("D", 0, 1, 1),
        ("R", 1, 0, 0),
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
    assert [(tally["party"], tally["yea"], tally["nay"]) for tally in line["by_party"]] == [
        ("D", 0, 1),
        ("R", 1, 0),
    ]


def test_a_roll_call_whose_members_do_not_add_up_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    roll.write_text(
        roll.read_text().replace("<yea-total>1</yea-total>", "<yea-total>3</yea-total>")
    )
    result = build(raw, tmp_path / "work", select=READS)
    assert result.returncode != 0
    assert "assert_house_positions_match_totals" in result.stdout


def test_a_senate_roll_call_whose_senators_do_not_add_up_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00001.xml"
    vote.write_text(vote.read_text().replace("<nays>1</nays>", "<nays>2</nays>"))
    result = build(raw, tmp_path / "work", select=READS)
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
    assert build(raw, work, select=READS).returncode == 0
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
        built,
        "select bioguide_id from int_vote_positions where chamber = 'H' and roll_number = 2 and party = 'R'",
    )
    assert bioguide_id == "P000009"


def test_a_vote_whose_member_the_crosswalk_lacks_blocks_the_build_naming_the_roll_call(tmp_path):
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00002.xml"
    vote.write_text(
        vote.read_text().replace(
            "<lis_member_id>S903</lis_member_id>", "<lis_member_id>S999</lis_member_id>"
        )
    )
    work = tmp_path / "work"
    result = build(raw, work, select=READS)
    assert result.returncode != 0
    assert "assert_vote_members_on_crosswalk" in result.stdout


def test_a_senator_giving_a_live_pair_counts_as_present(tmp_path):
    # Placeholder file: like Murkowski on vote 223 of the 115th Congress's 2nd session, the Senate counts a
    # senator "Present, Giving Live Pair" in its present total.
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00003.xml"
    text = vote.read_text().replace(
        "<present>0</present>\n<absent>1</absent>", "<present>1</present>\n<absent>0</absent>"
    )
    vote.write_text(
        text.replace(
            "<vote_cast>Not Voting</vote_cast>", "<vote_cast>Present, Giving Live Pair</vote_cast>"
        )
    )
    work = tmp_path / "work"
    assert build(raw, work, select=READS).returncode == 0
    [line] = [line for line in votes(work)["roll_calls"] if line["source_url"] == SENATE_VOTE_3]
    assert sum(tally["present"] for tally in line["by_party"]) == 1


def test_a_senate_motion_carried_with_no_tally_passes_with_every_senator_not_voting(tmp_path):
    # Placeholder file: like the motion to open the doors (116th Congress, 2nd session, vote 216), the file prints
    # 0-0 with a blank present and absent count, and lists every senator as Not Voting.
    raw = copy_fixtures(tmp_path)
    vote = raw / "2026" / "senate_votes" / "119_2" / "vote_119_2_00003.xml"
    text = vote.read_text()
    text = text.replace(
        "<yeas>2</yeas>\n<nays>1</nays>\n<present>0</present>\n<absent>1</absent>",
        "<yeas>0</yeas>\n<nays>0</nays>\n<present/>\n<absent/>",
    )
    for cast in ("Yea", "Nay"):
        text = text.replace(f"<vote_cast>{cast}</vote_cast>", "<vote_cast>Not Voting</vote_cast>")
    text = text.replace(
        "<tie_breaker_vote>Yea</tie_breaker_vote>", "<tie_breaker_vote></tie_breaker_vote>"
    )
    vote.write_text(text)
    assert build(raw, tmp_path / "work", select=READS).returncode == 0


def test_a_member_elect_who_was_never_sworn_may_sit_on_a_roll_call_as_not_voting(tmp_path):
    # Luke Letlow (L000555) died before being sworn in and is on the 117th Congress's first roll call as
    # Not Voting; rules/seeds/members_never_sworn.csv lists him. Placeholder file otherwise.
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    text = roll.read_text().replace(
        "<not-voting-total>0</not-voting-total>", "<not-voting-total>1</not-voting-total>"
    )
    letlow = (
        '<recorded-vote><legislator name-id="L000555" sort-field="Letlow" unaccented-name="Letlow" party="R"'
        ' state="LA" role="legislator">Letlow</legislator><vote>Not Voting</vote></recorded-vote>\n</vote-data>'
    )
    roll.write_text(text.replace("</vote-data>", letlow))
    assert build(raw, tmp_path / "work", select=READS).returncode == 0
    roll.write_text(
        roll.read_text().replace(
            "<vote>Not Voting</vote></recorded-vote>\n</vote-data>",
            "<vote>Yea</vote></recorded-vote>\n</vote-data>",
        )
    )
    result = build(raw, tmp_path / "work2", select=READS)
    assert result.returncode != 0
    assert "assert_vote_members_on_crosswalk" in result.stdout


def test_a_voted_bill_is_staged_from_its_congressgov_record(built):
    [row] = query(
        built,
        "select bill_type, bill_number, short_title, summary_first_sentence, sponsor_bioguide_id, congressgov_url"
        " from stg_congressgov__bills",
    )
    assert row == (
        "s",
        9999,
        "Placeholder Act of 2026",
        "This bill makes a placeholder change for tests.",
        "P000004",
        "https://www.congress.gov/bill/119th-congress/senate-bill/9999",
    )


def test_a_bill_is_staged_from_its_govinfo_record(built):
    [row] = query(
        built,
        "select bill_type, bill_number, short_title, summary_first_sentence, cosponsor_count, source_url"
        " from stg_govinfo__bills",
    )
    assert row == (
        "s",
        9999,
        "Placeholder Act of 2026",
        "This bill makes a placeholder change for tests.",
        2,
        "https://www.govinfo.gov/bulkdata/BILLSTATUS/119/s/BILLSTATUS-119s9999.xml",
    )


def test_votes_publish_positions_on_roll_calls_the_swipe_rule_does_not_count(built):
    # The Senate's nomination (roll 2) and the House's Call of the House (roll 1) are in votes since
    # step 3 published votes whole; before, only counted roll calls appeared here.
    rows = query(
        built,
        "select bioguide_id, position from votes where chamber = 'S' and roll_number = 2 order by member_id",
    )
    assert rows == [("P000002", "yes"), ("P000003", "not_voting"), ("P000004", "no")]
    rows = query(
        built,
        "select bioguide_id, position from votes where chamber = 'H' and roll_number = 1 order by member_id",
    )
    assert rows == [("P000001", "not_voting"), ("P000009", "present")]


def test_a_speaker_election_publishes_its_names_with_no_position(tmp_path):
    # A Speaker election prints a candidate's name as each member's vote: not a position, so position
    # stays null and position_as_filed keeps the name, and the build passes.
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    text = roll.read_text()
    text = text.replace("<rollcall-num>2</rollcall-num>", "<rollcall-num>50</rollcall-num>")
    text = text.replace("<legis-num>H R 9999</legis-num>", "<legis-num></legis-num>")
    text = text.replace("<vote-question>On Passage</vote-question>", "<vote-question>Election of the Speaker</vote-question>")
    text = text.replace("<vote>Yea</vote>", "<vote>Placeholder</vote>").replace("<vote>Nay</vote>", "<vote>Sample</vote>")
    totals_start = text.index("<vote-totals>")
    totals_end = text.index("</vote-totals>") + len("</vote-totals>")
    text = text[:totals_start] + text[totals_end:]
    (raw / "2026" / "house_votes" / "2026" / "roll050.xml").write_text(text)
    work = tmp_path / "work"
    assert build(raw, work, select=READS).returncode == 0
    rows = query(
        work,
        "select bioguide_id, position, position_as_filed from votes"
        " where chamber = 'H' and roll_number = 50 order by member_id",
    )
    assert rows == [("P000001", None, "Sample"), ("P000009", None, "Placeholder")]


def test_an_unrecognized_position_wording_on_an_ordinary_roll_call_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    roll = raw / "2026" / "house_votes" / "2026" / "roll002.xml"
    text = roll.read_text()
    text = text.replace("<rollcall-num>2</rollcall-num>", "<rollcall-num>51</rollcall-num>")
    text = text.replace("<yea-total>1</yea-total>", "<yea-total>0</yea-total>")
    text = text.replace("<vote>Yea</vote>", "<vote>Abstain</vote>")
    (raw / "2026" / "house_votes" / "2026" / "roll051.xml").write_text(text)
    result = build(raw, tmp_path / "work", select=READS)
    assert result.returncode != 0
    assert "assert_vote_positions_recognized" in result.stdout
