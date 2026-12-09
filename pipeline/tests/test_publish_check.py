import json

import pytest

from model.screens import Figure, MemberScreen
from publish.check import ScreenFileInvalid, check_screen

MEMBER = {
    "schema": "member/1",
    "candidate_id": "H6XX01001",
    "display_name": "Alex Placeholder",
    "party": "DEM",
    "state": "MI",
    "district": "01",
    "is_incumbent": True,
    "filed_thru": "2026-03-21",
    "summary_as_of": None,
    "summary_status": "behind",
    "figures": [{"key": "individual_itemized_cents", "label": "Individual gifts", "value": None}],
    "blocs": [],
    "top_donors": [],
    "ledger_pages": [],
}


def test_a_well_formed_file_passes():
    check_screen(MemberScreen, "members/H6XX01001.json", json.dumps(MEMBER))


def test_a_missing_field_fails_with_its_path():
    body = {key: value for key, value in MEMBER.items() if key != "summary_status"}
    with pytest.raises(ScreenFileInvalid, match="members/X.json"):
        check_screen(MemberScreen, "members/X.json", json.dumps(body))


def test_a_field_the_class_lacks_fails():
    with pytest.raises(ScreenFileInvalid, match="does not"):
        check_screen(MemberScreen, "members/X.json", json.dumps({**MEMBER, "zip_code": "48220"}))


def test_money_as_a_float_or_string_fails():
    for value in (1.5, "100"):
        with pytest.raises(ScreenFileInvalid):
            check_screen(Figure, "f", json.dumps({"key": "a", "label": "A", "value": value}))


def test_the_wrong_schema_fails():
    with pytest.raises(ScreenFileInvalid):
        check_screen(MemberScreen, "members/X.json", json.dumps({**MEMBER, "schema": "member/2"}))
