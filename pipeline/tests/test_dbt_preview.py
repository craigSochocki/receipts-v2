"""The hidden preview screen: Call the Map's calls, the roster serving now, and Senate money."""

import json
from collections import Counter
from datetime import date

from dbt_runner import FIXTURES, build, copy_fixtures, query

LEGISLATORS = FIXTURES / "2026" / "legislators" / "legislators-current.json"


def preview(built) -> dict:
    [(body,)] = query(built, "select body from preview_screen where path = 'preview.json'")
    return json.loads(body)


def test_race_counts_split_decided_from_open_and_leave_other_offices_out(built):
    assert preview(built)["race_counts"] == [
        {"chamber": "H", "races": 4, "decided": 3, "still_open": 1},
        {"chamber": "S", "races": 1, "decided": 1, "still_open": 0},
    ]


def test_each_race_names_its_winner_or_why_it_is_open(built):
    races = {race["race_id"]: race for race in preview(built)["races"]}
    assert sorted(races) == ["MI-01", "MI-02", "MI-03", "MN-01", "SEN-MI"]
    assert races["MI-01"] == {
        "race_id": "MI-01",
        "chamber": "H",
        "title": "Michigan 1st District",
        "status": "final",
        "reason": None,
        "winner": "Alex Placeholder",
        "party": "D",
    }
    assert races["MN-01"]["winner"] is None
    assert (races["MN-01"]["status"], races["MN-01"]["reason"]) == ("counting", "recount")


def test_the_roster_counts_members_serving_on_the_run_date(built):
    today = date.today().isoformat()
    serving = Counter()
    for member in json.loads(LEGISLATORS.read_text()):
        for term in member["terms"]:
            if term["start"] <= today < term["end"]:
                serving[("H" if term["type"] == "rep" else "S", term["party"])] += 1
    roster = preview(built)["roster"]
    assert {(line["chamber"], line["party"]): line["members"] for line in roster} == dict(serving)
    assert preview(built)["roster_as_of"] == today


PAC_GIFTS = [
    # A corporate PAC and a union PAC give to the senator's committee; a memo row doesn't count.
    ("C90000101|N|Q1|P2026|202604159000000201|24K|CCM|PLACEHOLDER DREW FOR SENATE|PLACEHOLDER CITY|MI|48220|||"
        "03202026|300|C90000005|S6XX00001|SB23.9|9000201|||4100000000000000201"),
    ("C90000102|N|Q1|P2026|202604159000000202|24K|CCM|PLACEHOLDER DREW FOR SENATE|PLACEHOLDER CITY|MI|48220|||"
        "03212026|200|C90000005|S6XX00001|SB23.9|9000202|||4100000000000000202"),
    ("C90000102|N|Q1|P2026|202604159000000203|24K|CCM|PLACEHOLDER DREW FOR SENATE|PLACEHOLDER CITY|MI|48220|||"
        "03222026|999|C90000005|S6XX00001|SB23.9|9000203|X||4100000000000000203"),
]


def test_senators_serving_now_carry_pac_and_corporate_pac_gifts(tmp_path):
    raw = copy_fixtures(tmp_path)
    roster = raw / "2026" / "legislators" / "legislators-current.json"
    members = json.loads(roster.read_text())
    for member in members:
        if member["id"]["bioguide"] == "P000004":
            member["id"]["fec"].append("S6XX00001")
    roster.write_text(json.dumps(members))
    with (raw / "2026" / "pas2" / "itpas2.txt").open("a") as pas2:
        pas2.write("\n".join(PAC_GIFTS) + "\n")
    also_filed_in_2024(raw, ("C90000101", "C90000102"))
    assert build(raw, tmp_path).returncode == 0

    screen = preview(tmp_path)
    assert screen["filed_thru"] == "2026-03-21"  # the memo row on the 22nd is not a counted gift
    [senator] = screen["senators"]
    assert senator == {
        "candidate_id": "S6XX00001",
        "display_name": "Drew Placeholder",
        "state": "MI",
        "party": "Democrat",
        "raised_cents": 120000,
        "pac_cents": 50000,
        "corporate_pac_cents": 30000,
    }


def also_filed_in_2024(raw, committee_ids):
    """The same PACs in 2024's committee master too, as long-lived PACs are."""
    rows = (raw / "2026" / "cm" / "cm.txt").read_text().splitlines()
    with (raw / "2024" / "cm" / "cm.txt").open("a") as older:
        older.writelines(f"{row}\n" for row in rows if row.split("|")[0] in committee_ids)
