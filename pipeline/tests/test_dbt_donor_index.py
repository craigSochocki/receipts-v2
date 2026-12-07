"""The donor list: the committees that gave the most this cycle, for the explore screen's Donors tab."""

import json

import pytest
from dbt_runner import build, copy_fixtures, query

from model.screens import SCREENS
from publish.check import check_screen

pytestmark = pytest.mark.dbt


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    work = tmp_path_factory.mktemp("donor_index")
    raw = copy_fixtures(work)
    result = build(raw, work)
    assert result.returncode == 0, result.stdout[-3000:]
    [(path, body)] = query(work, "select path, body from donor_index")
    check_screen(SCREENS["donor_index"], path, body)
    return work, path, json.loads(body)


def test_the_list_is_one_file_with_the_biggest_givers_first(built):
    _, path, screen = built
    assert path == "donors.json" and screen["schema"] == "donors/1"
    given = [line["given_cents"] for line in screen["donors"]]
    assert given == sorted(given, reverse=True)
    assert screen["donor_count"] == len(screen["donors"])


def test_a_listed_donor_matches_its_own_file(built):
    work, _, screen = built
    [line] = [d for d in screen["donors"] if d["committee_id"] == "C90000101"]
    assert (line["given_cents"], line["recipient_count"]) == (450000, 3)
    assert line["blocs"] == [{"bloc": "corporate_pac", "rule": "PAC sponsored by a corporation"}]
    listed = {d["committee_id"] for d in screen["donors"]}
    own_files = {path.removeprefix("donors/").removesuffix(".json") for (path,) in query(work, "select path from donor_screens")}
    assert listed == own_files
