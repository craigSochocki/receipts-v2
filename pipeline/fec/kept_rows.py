"""FEC files too large to keep whole: only the rows a mark reads are kept, zipped as our own file.

Individual gifts keep the rows that name another committee: earmarks,
conduit passes and gifts from PACs. Plain individual gifts and ActBlue
and WinRed traffic never touch a mark.

Committee-to-committee transactions keep a committee's refunds to other
committees (FEC transaction type 22Z): a candidate's committee sending
a PAC's gift back. The clean marks excuse a gift refunded in full.

Rows are read straight out of FEC's zip: unzipped, an individual-gift
file runs past 10 GB a cycle.
"""

import tempfile
import zipfile
from collections.abc import Callable
from functools import cache
from pathlib import Path

from fec.fetch_raw import RawFile, describe, download_from
from fec.files import FILES
from fec.seeds import named_committee_id

# Fields in both itcont.txt and itoth.txt, counted from 0.
COMMITTEE_ID, TRANSACTION_TYPE, ENTITY_TYPE, OTHER_ID = 0, 5, 6, 15
REFUND_TO_A_COMMITTEE = b"22Z"
# A fixed timestamp, so the same rows always make the same zip and the store keeps one copy.
ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


@cache
def platforms() -> frozenset[bytes]:
    return frozenset(named_committee_id(key).encode() for key in ("actblue", "winred"))


def names_another_committee(row: bytes) -> bool:
    fields = row.split(b"|")
    if fields[COMMITTEE_ID] in platforms() or fields[OTHER_ID] in platforms():
        return False
    return fields[OTHER_ID].startswith(b"C") or fields[ENTITY_TYPE] not in (b"IND", b"")


def is_refund_to_a_committee(row: bytes) -> bool:
    return row.split(b"|", TRANSACTION_TYPE + 1)[TRANSACTION_TYPE] == REFUND_TO_A_COMMITTEE


# Each key kept in part: the prefix its zip is named with, and the rows it keeps.
KEPT_ROWS: dict[str, tuple[str, Callable[[bytes], bool]]] = {
    "indiv": ("committee-named", names_another_committee),
    "oth": ("refunds", is_refund_to_a_committee),
}


def fetch_kept_rows(key: str, cycle: int, raw_dir: Path) -> RawFile:
    """The cycle's rows of this file that a mark reads, zipped as our own file."""
    fec_file = FILES[key]
    prefix, keep = KEPT_ROWS[key]
    target = raw_dir / str(cycle) / key / fec_file.file_name(cycle)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=raw_dir) as temp:
        fec_zip = Path(temp) / fec_file.zip_name(cycle)
        source = download_from(fec_file.url(cycle), fec_zip)
        with (
            zipfile.ZipFile(fec_zip) as archive,
            archive.open(fec_file.file_name(cycle)) as rows,
            target.open("wb") as kept,
        ):
            kept.writelines(row for row in rows if keep(row))
    zip_path = target.with_name(f"{prefix}-{fec_file.zip_name(cycle)}")
    zip_deterministically(target, zip_path)
    return describe(key, fec_file.url(cycle), target, raw_dir, zip_path, source)


def zip_deterministically(path: Path, zip_path: Path) -> None:
    info = zipfile.ZipInfo(path.name, date_time=ZIP_TIMESTAMP)
    info.compress_type = zipfile.ZIP_DEFLATED
    with (
        zipfile.ZipFile(zip_path, "w") as archive,
        path.open("rb") as file,
        archive.open(info, "w", force_zip64=True) as entry,
    ):
        while chunk := file.read(1 << 20):
            entry.write(chunk)
