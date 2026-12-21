"""Which House districts each ZIP code falls in, for member search's ZIP lookup (Dec 17, 2026).

The 120th Congress sits on new maps in nine states, and Census hasn't published a ZIP-to-district file for
them yet. So this joins two Census files on the 2020 census block: the 120th Congress block equivalency file
(block -> district) and the 2020 ZCTA-to-block relationship file (block -> ZIP code tabulation area, with
land area). A ZIP's districts are listed by their share of its land, largest first.

Writes site/public/zip-districts/<congress>/<first 3 digits>.json, each {"48220": ["MI-11"], ...}, so a
lookup downloads one small file.

Run once per Congress, from the repo root:
PYTHONPATH=pipeline python -m districts.zip_districts --out site/public/zip-districts
"""

import argparse
import csv
import io
import json
import urllib.request
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

CONGRESS = 120
BEF_URL = (
    "https://www2.census.gov/programs-surveys/decennial/rdo/mapping-files/2027/"
    "120-congressional-district-befs/cd120.zip"
)
ZCTA_BLOCK_URL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tabblock20_natl.txt"

STATE_FIPS = {
    "01": "AL",
    "02": "AK",
    "04": "AZ",
    "05": "AR",
    "06": "CA",
    "08": "CO",
    "09": "CT",
    "10": "DE",
    "11": "DC",
    "12": "FL",
    "13": "GA",
    "15": "HI",
    "16": "ID",
    "17": "IL",
    "18": "IN",
    "19": "IA",
    "20": "KS",
    "21": "KY",
    "22": "LA",
    "23": "ME",
    "24": "MD",
    "25": "MA",
    "26": "MI",
    "27": "MN",
    "28": "MS",
    "29": "MO",
    "30": "MT",
    "31": "NE",
    "32": "NV",
    "33": "NH",
    "34": "NJ",
    "35": "NM",
    "36": "NY",
    "37": "NC",
    "38": "ND",
    "39": "OH",
    "40": "OK",
    "41": "OR",
    "42": "PA",
    "44": "RI",
    "45": "SC",
    "46": "SD",
    "47": "TN",
    "48": "TX",
    "49": "UT",
    "50": "VT",
    "51": "VA",
    "53": "WA",
    "54": "WV",
    "55": "WI",
    "56": "WY",
    "72": "PR",
}
AT_LARGE = {"00", "98"}  # 98 is the District of Columbia's delegate seat
UNASSIGNED = "ZZ"  # blocks of water no district covers


def seat_id(block: str, district: str) -> str | None:
    """MI-11 from a block GEOID and its district code, or None for water and places outside the states."""
    state = STATE_FIPS.get(block[:2])
    if state is None or district == UNASSIGNED:
        return None
    return f"{state}-{'AL' if district in AT_LARGE else district}"


def read_bef(rows: Iterable[list[str]]) -> dict[str, str]:
    """Block GEOID -> seat id. Input rows contain only GEOID and CDFP."""
    seats: dict[str, str] = {}
    for row in rows:
        if len(row) < 2 or len(row[0]) != 15 or not row[0].isdigit():
            continue
        seat = seat_id(row[0], row[1].strip().zfill(2))
        if seat is not None:
            seats[row[0]] = seat
    return seats


def zip_districts(
    blocks: dict[str, str], zcta_rows: Iterable[dict[str, str]]
) -> dict[str, list[str]]:
    """ZIP -> seat ids, largest share of land first. A district holding only water blocks of a ZIP is left out."""
    land: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in zcta_rows:
        zcta, block = row["GEOID_ZCTA5_20"], row["GEOID_TABBLOCK_20"]
        seat = blocks.get(block)
        if zcta and seat is not None:
            land[zcta][seat] += int(row["AREALAND_PART"] or 0)
    return {
        zcta: [
            seat
            for seat, area in sorted(by_seat.items(), key=lambda item: (-item[1], item[0]))
            if area > 0
        ]
        or sorted(by_seat)
        for zcta, by_seat in land.items()
    }


def by_prefix(districts: dict[str, list[str]]) -> dict[str, dict[str, list[str]]]:
    files: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for zcta in sorted(districts):
        files[zcta[:3]][zcta] = districts[zcta]
    return files


def write(files: dict[str, dict[str, list[str]]], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for prefix, zips in files.items():
        (out / f"{prefix}.json").write_text(json.dumps(zips, separators=(",", ":")) + "\n")


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=300) as response:
        return response.read()


def _bef_rows(archive: bytes) -> Iterator[list[str]]:
    # The archive also contains overlapping state extracts. In the national
    # file STATEFP is the second column. Only CDFP identifies the district.
    with zipfile.ZipFile(io.BytesIO(archive)) as files, files.open(f"NationalCD{CONGRESS}.txt") as raw:
        rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
        for row in rows:
            yield [row["GEOID"], row["CDFP"]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="folder for <congress>/<prefix>.json files"
    )
    args = parser.parse_args()

    blocks = read_bef(_bef_rows(_download(BEF_URL)))
    if len(blocks) < 1_000_000:
        raise SystemExit(f"cd120.zip gave only {len(blocks)} blocks; check its layout")
    with urllib.request.urlopen(ZCTA_BLOCK_URL, timeout=300) as response:
        zcta_text = io.TextIOWrapper(response, encoding="utf-8-sig", newline="")
        districts = zip_districts(blocks, csv.DictReader(zcta_text, delimiter="|"))
    if len(districts) < 30_000:
        raise SystemExit(f"only {len(districts)} ZIP codes matched a district; check the ZCTA file")
    split = sum(1 for seats in districts.values() if len(seats) > 1)
    write(by_prefix(districts), args.out / str(CONGRESS))
    print(
        f"{len(districts)} ZIP codes, {split} in more than one district, from {len(blocks)} blocks"
    )


if __name__ == "__main__":
    main()
