import hashlib
import io
import json
import zipfile

import pytest

from fec.closed_cycles import MANIFEST, closed_cycles, fetch_closed
from fec.fetch_raw import describe_packed
from publish.closed import ClosedChecksumMismatch, restore_closed, store_closed
from publish.store import LocalStore
from votes import congress, files

BULK = "https://www.fec.gov/files/bulk-downloads"
INNER = {"cn": "cn.txt", "cm": "cm.txt", "ccl": "ccl.txt", "pas2": "itpas2.txt", "oth": "itoth.txt"}
AIPAC, ACTBLUE, WINRED = "C00797670", "C00401224", "C00694323"


def indiv_row(committee: str, transaction: str, entity: str, other_id: str, source_id: str) -> str:
    """One itcont.txt line: 21 pipe-separated fields, the ones the filter reads filled in."""
    fields = [""] * 21
    fields[0], fields[5], fields[6], fields[7] = committee, transaction, entity, "PLACEHOLDER, DONOR"
    fields[14], fields[15], fields[20] = "100", other_id, source_id
    return "|".join(fields) + "\n"


PLAIN_GIFT = indiv_row("C00000001", "15", "IND", "", "1")
EARMARKED_THROUGH_AIPAC = indiv_row("C00000001", "15E", "IND", AIPAC, "2")
AIPAC_PASSES_IT_ON = indiv_row(AIPAC, "24T", "IND", "C00000001", "3")
EARMARKED_THROUGH_ACTBLUE = indiv_row("C00000001", "15E", "IND", ACTBLUE, "4")
ACTBLUE_PASSES_IT_ON = indiv_row(ACTBLUE, "24T", "IND", "C00000001", "5")
EARMARKED_THROUGH_WINRED = indiv_row("C00000002", "15E", "IND", WINRED, "6")
FROM_A_PAC_NAMED_WITHOUT_ID = indiv_row("C00000001", "15E", "PAC", "", "7")
ALL_INDIV_ROWS = (
    PLAIN_GIFT
    + EARMARKED_THROUGH_AIPAC
    + AIPAC_PASSES_IT_ON
    + EARMARKED_THROUGH_ACTBLUE
    + ACTBLUE_PASSES_IT_ON
    + EARMARKED_THROUGH_WINRED
    + FROM_A_PAC_NAMED_WITHOUT_ID
)


def oth_row(committee: str, transaction: str, other_id: str, source_id: str) -> str:
    """One itoth.txt line: 21 pipe-separated fields, the ones the filter reads filled in."""
    fields = [""] * 21
    fields[0], fields[5], fields[14], fields[15], fields[20] = committee, transaction, "500", other_id, source_id
    return "|".join(fields) + "\n"


REFUND_TO_A_PAC = oth_row("C00000001", "22Z", "C00000009", "11")
TRANSFER_IN = oth_row("C00000001", "18K", "C00000009", "12")
PAC_GETS_ITS_REFUND = oth_row("C00000009", "17R", "C00000001", "13")
ALL_OTH_ROWS = REFUND_TO_A_PAC + TRANSFER_IN + PAC_GETS_ITS_REFUND


def zipped(name: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(name, text)
    return buffer.getvalue()


def zipped_indiv(text: str) -> bytes:
    """FEC's individual-gift zip: itcont.txt plus by_date/ copies of the same rows."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("itcont.txt", text)
        archive.writestr("by_date/itcont_2024_20240101_20240630.txt", text)
    return buffer.getvalue()


@pytest.fixture
def fake_fec(monkeypatch):
    """FEC serving every closed cycle's committee files, each with its own placeholder text."""
    requested: list[str] = []

    def urlopen(url):
        requested.append(url)
        folder, zip_name = url.removeprefix(f"{BULK}/").split("/")
        key = zip_name.removesuffix(".zip")[:-2]
        if key == "indiv":
            return io.BytesIO(zipped_indiv(ALL_INDIV_ROWS))
        if key == "oth":
            return io.BytesIO(zipped("itoth.txt", ALL_OTH_ROWS))
        if key == "weball":
            return io.BytesIO(zipped(f"weball{folder[2:]}.txt", f"weball {folder}\n"))
        return io.BytesIO(zipped(INNER[key], f"{key} {folder}\n"))

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    monkeypatch.setattr("fec.closed_cycles.fetch_congress_votes", placeholder_congress_votes)
    return requested


def placeholder_congress_votes(key, number, today, folder, raw_dir, last_night=None):
    """One placeholder vote file per Congress and chamber, packed the way the real fetch packs a year."""
    target = folder / str(congress.years(number)[0])
    target.mkdir(parents=True)
    (target / "roll001.xml").write_text(f"placeholder {key} {number} by {today}\n")
    return [describe_packed(key, f"placeholder://{key}/{number}", files.pack(target), raw_dir)]


def test_linkages_start_in_2000_and_the_rest_in_1980():
    assert list(closed_cycles("ccl", 2026)) == list(range(2000, 2026, 2))
    assert closed_cycles("pas2", 2026)[0] == 1980
    assert closed_cycles("cn", 2026)[-1] == 2024


def test_individual_gifts_start_with_aipacs_first_cycle():
    assert list(closed_cycles("indiv", 2026)) == [2022, 2024]


def test_committee_to_committee_files_start_in_1980():
    assert closed_cycles("oth", 2026)[0] == 1980


def test_closed_committee_to_committee_files_keep_only_refunds_to_committees(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path)
    assert (tmp_path / "1980/oth/itoth.txt").read_text() == REFUND_TO_A_PAC
    assert (tmp_path / "1980/oth/refunds-oth80.zip").exists()


def test_closed_individual_files_keep_only_gifts_that_name_another_committee(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path)
    kept = (tmp_path / "2024/indiv/itcont.txt").read_text()
    assert kept == EARMARKED_THROUGH_AIPAC + AIPAC_PASSES_IT_ON + FROM_A_PAC_NAMED_WITHOUT_ID
    assert not list((tmp_path / "2024/indiv").glob("by_date*"))
    assert f"{BULK}/2022/indiv22.zip" in fake_fec


def test_the_same_filtered_rows_make_the_same_zip(tmp_path, fake_fec):
    first = {entry.path: entry.zip_sha256 for entry in fetch_closed(2026, tmp_path / "first")}
    second = {entry.path: entry.zip_sha256 for entry in fetch_closed(2026, tmp_path / "second")}
    assert first["2024/indiv/itcont.txt"] == second["2024/indiv/itcont.txt"]


def test_fetch_closed_lays_out_every_cycle_beside_the_current_one(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path)
    assert (tmp_path / "1980/pas2/itpas2.txt").read_text() == "pas2 1980\n"
    assert (tmp_path / "2000/ccl/ccl.txt").read_text() == "ccl 2000\n"
    assert not (tmp_path / "1998/ccl").exists()
    assert not (tmp_path / "2026").exists()
    assert f"{BULK}/1980/cn80.zip" in fake_fec


def test_the_closed_manifest_lists_every_file_with_its_cycle(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path)
    manifest = json.loads((tmp_path / MANIFEST).read_text())
    assert manifest["before_cycle"] == 2026
    paths = {entry["path"] for entry in manifest["files"]}
    assert len(paths) == 5 * 23 + 13 + 2 + 4 * 2
    assert "2024/pas2/itpas2.txt" in paths


def test_stored_cycles_restore_byte_for_byte(tmp_path, fake_fec):
    fetched, restored = tmp_path / "fetched", tmp_path / "restored"
    fetch_closed(2026, fetched)
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, fetched)
    fake_fec.clear()
    restore_closed(store, restored, 2026)
    assert fake_fec == []
    assert (restored / "1992/cm/cm.txt").read_bytes() == (fetched / "1992/cm/cm.txt").read_bytes()
    indiv = "2022/indiv/itcont.txt"
    assert (restored / indiv).read_bytes() == (fetched / indiv).read_bytes()
    assert (restored / MANIFEST).read_bytes() == (fetched / MANIFEST).read_bytes()


def test_a_stored_zip_that_changed_fails_the_restore(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path / "fetched")
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, tmp_path / "fetched")
    [entry] = [
        entry
        for entry in json.loads((tmp_path / "fetched" / MANIFEST).read_text())["files"]
        if entry["path"] == "2024/pas2/itpas2.txt"
    ]
    store.put(
        f"closed/{entry['zip_sha256']}.zip", zipped("itpas2.txt", "tampered\n"), "application/zip"
    )
    with pytest.raises(ClosedChecksumMismatch, match="2024/pas2"):
        restore_closed(store, tmp_path / "restored", 2026)


def test_with_nothing_stored_yet_the_restore_fetches_from_fec(tmp_path, fake_fec):
    restore_closed(LocalStore(tmp_path / "bucket"), tmp_path / "restored", 2026)
    assert (tmp_path / "restored/2010/cn/cn.txt").read_text() == "cn 2010\n"


def test_campaign_summaries_start_in_1980_named_for_their_cycle(tmp_path, fake_fec):
    assert closed_cycles("weball", 2026)[0] == 1980
    fetch_closed(2026, tmp_path)
    assert (tmp_path / "1996/weball/weball96.txt").read_text() == "weball 1996\n"
    assert (tmp_path / "2024/weball/weball24.txt").read_text() == "weball 2024\n"


def test_a_family_the_last_monthly_run_did_not_store_is_fetched_from_fec(tmp_path, fake_fec):
    fetched = tmp_path / "fetched"
    fetch_closed(2026, fetched)
    manifest = json.loads((fetched / MANIFEST).read_text())
    manifest["files"] = [entry for entry in manifest["files"] if entry["key"] != "weball"]
    (fetched / MANIFEST).write_text(json.dumps(manifest))
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, fetched)
    fake_fec.clear()
    restore_closed(store, tmp_path / "restored", 2026)
    assert fake_fec == [f"{BULK}/{cycle}/weball{cycle % 100:02d}.zip" for cycle in range(1980, 2026, 2)]
    assert (tmp_path / "restored/2024/weball/weball24.txt").read_text() == "weball 2024\n"
    restored = json.loads((tmp_path / "restored" / MANIFEST).read_text())
    assert "2024/weball/weball24.txt" in {entry["path"] for entry in restored["files"]}


def test_storing_the_same_month_twice_keeps_one_copy(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path / "fetched")
    store = LocalStore(tmp_path / "bucket")
    first = store_closed(store, tmp_path / "fetched")
    assert store_closed(store, tmp_path / "fetched") == first
    assert hashlib.sha256(store.get(first) or b"").hexdigest() in first


def test_the_publish_cli_stores_and_restores_closed_cycles(tmp_path, fake_fec):
    from publish.__main__ import main

    fetch_closed(2026, tmp_path / "fetched")
    bucket = f"local:{tmp_path / 'bucket'}"
    main(["closed", "--store", bucket, "--raw-dir", str(tmp_path / "fetched")])
    main(["restore-closed", "--store", bucket, "--raw-dir", str(tmp_path / "restored"), "2026"])
    assert (tmp_path / "restored/2024/ccl/ccl.txt").read_text() == "ccl 2024\n"


def test_the_closed_congresses_are_the_115th_to_the_118th():
    assert congress.ending_in(2026) == 119
    assert list(congress.closed(2026)) == [115, 116, 117, 118]


def test_each_closed_congresses_votes_file_under_its_second_years_cycle_through_its_end(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path)
    assert (tmp_path / "2018/house_votes/2017/roll001.xml").read_text() == (
        "placeholder house_votes 115 by 2018-12-31\n"
    )
    assert (tmp_path / "2024/senate_votes/2023.zip").exists()
    assert not (tmp_path / "2026/house_votes").exists()


def test_stored_votes_restore_unpacked(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path / "fetched")
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, tmp_path / "fetched")
    restore_closed(store, tmp_path / "restored", 2026)
    assert (tmp_path / "restored/2020/senate_votes/2019/roll001.xml").read_text() == (
        "placeholder senate_votes 116 by 2020-12-31\n"
    )
    assert (tmp_path / "restored/2020/senate_votes/2019.zip").read_bytes() == (
        tmp_path / "fetched/2020/senate_votes/2019.zip"
    ).read_bytes()


def test_a_stored_votes_zip_that_changed_fails_the_restore(tmp_path, fake_fec):
    fetch_closed(2026, tmp_path / "fetched")
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, tmp_path / "fetched")
    [entry] = [
        entry
        for entry in json.loads((tmp_path / "fetched" / MANIFEST).read_text())["files"]
        if entry["path"] == "2022/house_votes/2021.zip"
    ]
    store.put(f"closed/{entry['sha256']}.zip", zipped("roll001.xml", "tampered\n"), "application/zip")
    with pytest.raises(ClosedChecksumMismatch, match="2022/house_votes"):
        restore_closed(store, tmp_path / "restored", 2026)


def test_a_month_stored_before_votes_were_kept_has_its_votes_fetched_on_restore(tmp_path, fake_fec, monkeypatch):
    with monkeypatch.context() as before_votes:
        before_votes.setattr("fec.closed_cycles.fetch_closed_votes", lambda current, raw_dir: [])
        fetch_closed(2026, tmp_path / "fetched")
    store = LocalStore(tmp_path / "bucket")
    store_closed(store, tmp_path / "fetched")
    restore_closed(store, tmp_path / "restored", 2026)
    assert (tmp_path / "restored/2018/house_votes/2017/roll001.xml").exists()
    assert (tmp_path / "restored/1992/cm/cm.txt").read_text() == "cm 1992\n"
