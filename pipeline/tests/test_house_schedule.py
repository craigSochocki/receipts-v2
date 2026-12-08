"""The House's weekly floor schedule files, read into scheduled items. Fixture data is placeholder."""

import hashlib
import zipfile
from datetime import date, datetime
from pathlib import Path

import pytest

from fec.fetch_raw import fetch_schedule, main
from schedule.house import bill_key, fetch_weeks, mondays, read_saved, read_week, week_url
from votes.files import pack, unpacked_count

WEEK = (Path(__file__).parent / "fixtures" / "schedule" / "20260831.xml").read_bytes()


def test_a_week_reads_its_congress_and_date():
    week = read_week(WEEK)
    assert (week.congress, week.week_date) == (119, date(2026, 8, 31))


def test_each_item_keeps_its_category_as_a_short_name():
    assert [item.category for item in read_week(WEEK).items] == [
        "suspension", "suspension", "rule", "rule", "may_be_considered",
    ]


def test_a_removed_item_keeps_its_row_with_the_removal_time():
    pulled = read_week(WEEK).items[1]
    assert (pulled.bill_key, pulled.removed_at) == ("119-s-442", datetime(2026, 8, 28, 9, 0))
    assert read_week(WEEK).items[0].removed_at is None


def test_an_item_keeps_its_number_and_text_as_printed():
    first = read_week(WEEK).items[0]
    assert (first.item_id, first.legis_num, first.floor_text) == (
        "900001", "H.R. 9991", "Placeholder Suspension Act of 2026, as amended",
    )
    assert first.added_at == datetime(2026, 8, 25, 5, 53, 2, 910000)


@pytest.mark.parametrize(
    ("printed", "key"),
    [
        ("H.R. 4795.", "119-hr-4795"),
        ("H.R.1869 ", "119-hr-1869"),
        ("S. 442", "119-s-442"),
        ("H.Res. 1500", "119-hres-1500"),
        ("H.J.Res. 12", "119-hjres-12"),
        ("H.Con.Res. 7", "119-hconres-7"),
        ("S.J.Res. 3", "119-sjres-3"),
        ("S.Con.Res. 2", "119-sconres-2"),
        ("S.Res. 9", "119-sres-9"),
        ("H R 6644", "119-hr-6644"),
        ("Senate Amendment to H.R. 9993", None),
        ("PN1234", None),
        ("", None),
    ],
)
def test_a_printed_number_becomes_a_bill_key_only_when_it_names_one_bill(printed, key):
    assert bill_key(119, printed) == key


def test_a_week_file_lives_under_its_monday():
    assert week_url(date(2017, 3, 6)) == "https://docs.house.gov/billsthisweek/20170306/20170306.xml"


def test_mondays_run_from_the_first_on_or_after_the_start_through_the_end():
    assert mondays(date(2025, 1, 3), date(2025, 1, 20)) == [date(2025, 1, 6), date(2025, 1, 13), date(2025, 1, 20)]


def test_a_recess_week_with_no_file_is_skipped_and_the_rest_are_packed(tmp_path, monkeypatch):
    served = {week_url(date(2026, 8, 31)): WEEK}
    monkeypatch.setattr("schedule.house.fetch", served.get)
    monkeypatch.setattr("schedule.house.fetch_each", lambda items, save: [save(item) for item in items])
    archive = fetch_weeks(date(2026, 8, 24), date(2026, 9, 7), tmp_path / "119")
    assert archive is not None and unpacked_count(archive) == 1
    assert [path.name for path in (tmp_path / "119").glob("*.xml")] == ["20260831.xml"]


def test_a_week_already_saved_is_not_fetched_again(tmp_path, monkeypatch):
    folder = tmp_path / "119"
    folder.mkdir()
    (folder / "20260831.xml").write_bytes(WEEK)
    asked = []
    monkeypatch.setattr("schedule.house.fetch", lambda url: asked.append(url))
    monkeypatch.setattr("schedule.house.fetch_each", lambda items, save: [save(item) for item in items])
    fetch_weeks(date(2026, 8, 31), date(2026, 9, 7), folder)
    assert asked == [week_url(date(2026, 9, 7))]


def test_the_nightly_fetch_reads_the_sitting_congress_through_next_week(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("schedule.house.fetch_weeks", lambda start, end, folder: asked.append((start, end, folder)))
    assert fetch_schedule(2026, tmp_path, date(2026, 12, 8)) == []
    assert asked == [(date(2025, 1, 3), date(2026, 12, 15), tmp_path / "2026" / "house_schedule" / "119")]


def test_the_nightly_command_accepts_the_schedule_key(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("fec.fetch_raw.fetch_raw", lambda keys, cycle, raw_dir, last_night=None: asked.append(keys))
    monkeypatch.setattr("sys.argv", ["fetch_raw", "--raw-dir", str(tmp_path), "2026", "house_schedule"])
    main()
    assert asked == [["house_schedule"]]


def test_a_saved_week_keeps_the_checksum_of_the_copy_it_was_read_from(tmp_path):
    folder = tmp_path / "2026" / "house_schedule" / "119"
    folder.mkdir(parents=True)
    (folder / "20260831.xml").write_bytes(WEEK)
    [(week, url, sha256)] = read_saved(tmp_path)
    assert (week.week_date, url) == (date(2026, 8, 31), week_url(date(2026, 8, 31)))
    assert sha256 == hashlib.sha256(WEEK).hexdigest()


class LastNightWith:
    """Last night's store holding one schedule zip."""

    snapshot_id = "2026-12-07"

    def __init__(self, archive: Path, raw_dir: Path):
        self.archive, self.raw_dir = archive, raw_dir

    def find(self, key, url):
        return {"path": self.archive.relative_to(self.raw_dir).as_posix()}

    def restore(self, entry, raw_dir):
        return True


def test_a_week_changed_since_last_night_is_saved_again(tmp_path, monkeypatch):
    folder = tmp_path / "2026" / "house_schedule" / "119"
    folder.mkdir(parents=True)
    (folder / "20261207.xml").write_bytes(WEEK)
    last_night = LastNightWith(pack(folder), tmp_path)
    (folder / "20261207.xml").unlink()
    changed = WEEK.replace(b"Placeholder Suspension Act", b"Placeholder Suspension Act, Revised")
    served = {week_url(date(2026, 12, 7)): changed}
    monkeypatch.setattr("schedule.house.fetch", served.get)
    monkeypatch.setattr("schedule.house.fetch_each", lambda items, save: [save(item) for item in items])
    monkeypatch.setattr("schedule.house.mondays", lambda start, end: [date(2026, 12, 7)])
    [raw_file] = fetch_schedule(2026, tmp_path, date(2026, 12, 8), last_night)
    with zipfile.ZipFile(tmp_path / raw_file.path) as archive:
        assert archive.read("20261207.xml") == changed
