import io
import json
import zipfile
from pathlib import Path

from districts.zip_districts import _bef_rows, by_prefix, read_bef, seat_id, write, zip_districts

MI_BLOCK, MI_BLOCK_2, AK_BLOCK = "261635001001000", "261635001001001", "020200001001000"


def test_seat_id_names_at_large_and_skips_water():
    assert seat_id(MI_BLOCK, "11") == "MI-11"
    assert seat_id(AK_BLOCK, "00") == "AK-AL"
    assert seat_id("110010001001000", "98") == "DC-AL"
    assert seat_id(MI_BLOCK, "ZZ") is None


def test_read_bef_skips_headers_and_pads_district():
    rows = [["BLOCKID", "CDFP"], [MI_BLOCK, "11"], [MI_BLOCK_2, "5"], ["short"]]
    assert read_bef(rows) == {MI_BLOCK: "MI-11", MI_BLOCK_2: "MI-05"}


def row(zcta: str, block: str, land: int) -> dict[str, str]:
    return {"GEOID_ZCTA5_20": zcta, "GEOID_TABBLOCK_20": block, "AREALAND_PART": str(land)}


def test_split_zip_lists_largest_share_first_and_drops_water_only_district():
    blocks = {MI_BLOCK: "MI-11", MI_BLOCK_2: "MI-12", AK_BLOCK: "AK-AL"}
    rows = [
        row("48220", MI_BLOCK, 100),
        row("48221", MI_BLOCK, 30),
        row("48221", MI_BLOCK_2, 70),
        row("48222", MI_BLOCK, 50),
        row("48222", AK_BLOCK, 0),
        row("99501", "999999999999999", 10),
    ]
    assert zip_districts(blocks, rows) == {
        "48220": ["MI-11"],
        "48221": ["MI-12", "MI-11"],
        "48222": ["MI-11"],
    }


def test_writes_one_file_per_prefix(tmp_path):
    write(by_prefix({"48220": ["MI-11"], "48221": ["MI-12"], "99501": ["AK-AL"]}), tmp_path)
    assert json.loads((tmp_path / "482.json").read_text()) == {
        "48220": ["MI-11"],
        "48221": ["MI-12"],
    }
    assert json.loads((tmp_path / "995.json").read_text()) == {"99501": ["AK-AL"]}


def test_national_file_uses_the_district_not_the_state_code():
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as files:
        files.writestr(
            "NationalCD120.txt",
            "GEOID,STATEFP,COUNTYFP,TRACTCE,BLOCKCE,CDFP\r\n010010201001000,01,001,020100,1000,06\r\n",
        )
        files.writestr("CD120_01.txt", "GEOID,CDFP\n010010201001000,01\n")
    assert read_bef(_bef_rows(archive.getvalue())) == {"010010201001000": "AL-06"}


def test_published_zip_map_covers_single_split_and_at_large_seats():
    folder = Path(__file__).resolve().parents[2] / "site/public/zip-districts/120"
    files = list(folder.glob("*.json"))
    assert len(files) == 894
    districts = {}
    for file in files:
        rows = json.loads(file.read_text())
        assert all(len(code) == 5 and code.startswith(file.stem) for code in rows)
        districts.update(rows)
    assert len(districts) == 33_774
    assert sum(len(seats) > 1 for seats in districts.values()) == 5_842
    assert districts["48220"] == ["MI-11"]
    assert districts["48221"] == ["MI-13", "MI-12"]
    assert districts["03579"] == ["ME-02", "NH-02"]
    assert districts["99501"] == ["AK-AL"]
