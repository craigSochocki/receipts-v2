import json
from datetime import date
from pathlib import Path

import duckdb
import pytest

from model.screens import SCREENS
from publish.canonical import ScreenFile, canonical, checker_fingerprint, digest, read_screens
from publish.check import ScreenFileInvalid
from publish.snapshot import (
    SHARD_LIMIT,
    build_shards,
    checked_files,
    find_shard,
    next_snapshot_id,
    plan,
    referenced_hashes,
    shard_key,
    shard_keys,
)

D = date(2026, 3, 31)
NONE: frozenset[str] = frozenset()

MEMBER = {
    "schema": "member/1",
    "candidate_id": "H6XX01001",
    "display_name": "Alex Placeholder",
    "party": "DEM",
    "state": "XX",
    "district": "01",
    "is_incumbent": True,
    "filed_thru": "2026-03-21",
    "summary_as_of": "2026-03-31",
    "summary_status": "matches",
    "figures": [{"key": "individual_itemized_cents", "label": "Individual gifts", "value": 280050}],
    "blocs": [],
    "top_donors": [],
    "ledger_pages": [],
}

FILES = [
    ScreenFile("members/H6XX01001.json", canonical(MEMBER)),
    ScreenFile(
        "members/H6XX02002.json",
        canonical({**MEMBER, "candidate_id": "H6XX02002", "district": "02"}),
    ),
    ScreenFile(
        "members/H6YY01003.json", canonical({**MEMBER, "candidate_id": "H6YY01003", "state": "YY"})
    ),
    ScreenFile("donors/C00123456.json", canonical({"placeholder": "donor"})),
    ScreenFile("story.json", canonical({"placeholder": "story"})),
]


def hashes_of(files: list[ScreenFile]) -> set[str]:
    return {digest(file.body) for file in files}


def with_changed(files: list[ScreenFile], path: str) -> list[ScreenFile]:
    return [ScreenFile(f.path, f.body + b" ") if f.path == path else f for f in files]


def referenced(snapshot) -> frozenset[str]:
    return referenced_hashes(snapshot.root, lambda hash_: snapshot.blobs[hash_])


def test_canonical_ignores_key_order_and_whitespace():
    assert canonical({"b": 1, "a": 2}) == canonical({"a": 2, "b": 1}) == b'{"a":2,"b":1}'


def test_canonical_refuses_nan():
    with pytest.raises(ValueError):
        canonical({"a": float("nan")})


def test_same_input_same_root():
    assert (
        plan("2026-12-07", FILES, D, {}, NONE).root == plan("2026-12-07", FILES, D, {}, NONE).root
    )


def test_root_names_the_snapshot_its_date_its_shards_and_archive():
    root = json.loads(plan("2026-12-07", FILES, D, {"contributions": "ab12"}, NONE).root)
    assert root["snapshot"] == "2026-12-07" and root["filed_thru"] == "2026-03-31"
    assert set(root["shards"]) == {"members-XX", "members-YY", "donors-56", "story"}
    assert root["archive"] == {"contributions": "ab12"}


def test_first_snapshot_uploads_every_file_and_shard():
    first = plan("2026-12-07", FILES, D, {}, NONE)
    assert hashes_of(FILES) <= set(first.blobs) and len(first.blobs) == len(FILES) + 4


def test_unchanged_files_are_not_uploaded_again():
    first = plan("2026-12-07", FILES, D, {}, NONE)
    second = plan("2026-12-08", FILES, D, {}, referenced(first))
    assert second.blobs == {}


def test_one_changed_member_uploads_one_file_and_its_shard():
    first = plan("2026-12-07", FILES, D, {}, NONE)
    second = plan(
        "2026-12-08", with_changed(FILES, "members/H6XX01001.json"), D, {}, referenced(first)
    )
    assert len(second.blobs) == 2


def test_two_paths_with_the_same_body_share_one_blob():
    files = [ScreenFile("donors/C00000001.json", b"{}"), ScreenFile("donors/C00000002.json", b"{}")]
    assert (
        len([h for h in plan("2026-12-07", files, None, {}, NONE).blobs if h == digest(b"{}")]) == 1
    )


def test_a_snapshot_with_no_filed_thru_says_null():
    assert json.loads(plan("2026-12-07", FILES, None, {}, NONE).root)["filed_thru"] is None


def test_shard_keys():
    assert shard_key("members/H6TX07123.json") == "members-TX"
    assert shard_key("ledger/H6TX07123/C00123456-1234567-1.json") == "ledger-TX"
    assert shard_keys("members/S4VT00033.json") == ["members-VT", "members-VT-00", "members-VT-00-S4VT00033"]
    assert shard_key("ledger/S4VT00033/C00411330-1234567-1.json") == "ledger-VT"
    assert shard_key("donors/C00123456.json") == "donors-56"
    assert shard_key("story.json") == "story"


@pytest.mark.parametrize(
    "path", ["members/../x.json", "ledger/H6TX07123/x.json", "other/a.json", "/story.json"]
)
def test_unknown_paths_are_refused(path):
    with pytest.raises(ValueError, match="not a screen path"):
        shard_key(path)


def big_state() -> list[ScreenFile]:
    """One state with enough ledger pages to pass the shard limit several times over."""
    files = []
    for district in range(1, 39):
        candidate = f"H6TX{district:02d}123"
        for page in range(1, 60):
            path = f"ledger/{candidate}/C00{district:06d}-1234567-{page}.json"
            files.append(ScreenFile(path, canonical({"page": path})))
    return files


def test_shards_stay_small_and_every_path_is_found():
    files = big_state()
    shards = build_shards(files)
    assert len(shards) > 1 and max(len(body) for body in shards.values()) <= SHARD_LIMIT
    hashes = {key: digest(body) for key, body in shards.items()}
    for file in files:
        key = find_shard(file.path, hashes)
        assert key is not None and json.loads(shards[key])[file.path] == digest(file.body)


def test_a_small_state_keeps_one_shard():
    assert set(build_shards(FILES[:2])) == {"members-XX"}


def test_second_publish_same_day():
    assert next_snapshot_id(date(2026, 12, 7), set()) == "2026-12-07"
    assert next_snapshot_id(date(2026, 12, 7), {"2026-12-07"}) == "2026-12-07.2"
    assert next_snapshot_id(date(2026, 12, 7), {"2026-12-07", "2026-12-07.2"}) == "2026-12-07.3"


def write_screen_parquet(out_dir: Path, rows_by_model: dict[str, list[tuple[str, str]]]) -> None:
    for model in SCREENS:
        rows = rows_by_model.get(model, [])
        table = out_dir / f"{model}.parquet"
        con = duckdb.connect()
        con.execute("create table t (path varchar, body varchar)")
        if rows:
            con.executemany("insert into t values (?, ?)", rows)
        con.execute(f"copy t to '{table}' (format parquet)")
        con.close()


def test_screens_are_read_checked_and_made_canonical(tmp_path):
    write_screen_parquet(
        tmp_path, {"member_screens": [("members/H6XX01001.json", json.dumps(MEMBER, indent=2))]}
    )
    assert read_screens(tmp_path) == [ScreenFile("members/H6XX01001.json", canonical(MEMBER))]


def test_invalid_body_is_refused_with_its_path(tmp_path):
    write_screen_parquet(
        tmp_path, {"member_screens": [("members/X.json", '{"schema": "member/1"}')]}
    )
    with pytest.raises(ScreenFileInvalid, match="members/X.json"):
        read_screens(tmp_path)


def test_a_file_an_earlier_snapshot_checked_at_the_same_path_is_not_checked_again(tmp_path):
    body = '{"schema": "member/1"}'  # would fail the check
    write_screen_parquet(tmp_path, {"member_screens": [("members/X.json", body)]})
    passed_before = frozenset({("members/X.json", digest(canonical(json.loads(body))))})
    assert read_screens(tmp_path, passed_before) == [
        ScreenFile("members/X.json", canonical(json.loads(body)))
    ]


def test_the_same_bytes_at_another_path_are_checked(tmp_path):
    body = '{"schema": "member/1"}'
    write_screen_parquet(tmp_path, {"member_screens": [("members/Y.json", body)]})
    passed_before = frozenset({("members/X.json", digest(canonical(json.loads(body))))})
    with pytest.raises(ScreenFileInvalid, match="members/Y.json"):
        read_screens(tmp_path, passed_before)


def test_a_root_records_the_check_its_files_passed():
    snapshot = plan("2026-12-07", FILES, D, {}, NONE, "abc")
    assert json.loads(snapshot.root)["checked_with"] == "abc"


def test_files_count_as_checked_only_under_the_same_check():
    snapshot = plan("2026-12-07", FILES, D, {}, NONE, "abc")
    root = json.loads(snapshot.root)
    shards = {hash_: snapshot.blobs[hash_] for hash_ in root["shards"].values()}
    expected = {(file.path, digest(file.body)) for file in FILES}
    assert checked_files(snapshot.root, shards, "abc") == expected
    assert checked_files(snapshot.root, shards, "a newer check") == frozenset()


def test_the_check_fingerprint_is_stable():
    assert checker_fingerprint() == checker_fingerprint() and len(checker_fingerprint()) == 64


def test_a_missing_screen_table_is_refused(tmp_path):
    with pytest.raises(FileNotFoundError, match="member_screens"):
        read_screens(tmp_path)


def test_the_preview_file_has_a_shard_of_its_own():
    assert shard_keys("preview.json") == ["preview"]


def test_the_votes_file_has_a_shard_of_its_own():
    assert shard_keys("votes.json") == ["votes"]


def test_the_explore_file_has_a_shard_of_its_own():
    assert shard_keys("explore.json") == ["explore"]


def test_the_donor_list_has_a_shard_apart_from_each_donors_file():
    assert shard_keys("donors.json") == ["donor-index"]
    assert shard_keys("ask-samples.json") == ["ask-samples"]
    assert shard_keys("donors/C90000101.json")[0] == "donors-01"


def test_the_review_queue_has_a_shard_of_its_own():
    assert shard_keys("review.json") == ["review"]


def test_a_members_votes_file_shards_like_the_members_file_and_the_roll_calls_file_stands_alone():
    assert shard_keys("member-votes/S4VT00033.json") == [
        "member-votes-VT",
        "member-votes-VT-00",
        "member-votes-VT-00-S4VT00033",
    ]
    assert shard_keys("roll-calls.json") == ["roll-calls"]
    assert shard_keys("verdict.json") == ["verdict"]


def test_a_members_profile_shards_like_the_members_file():
    assert shard_keys("profiles/H6TX07123.json") == ["profiles-TX", "profiles-TX-07", "profiles-TX-07-H6TX07123"]
