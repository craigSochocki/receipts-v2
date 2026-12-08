"""The House's floor schedule from its weekly "Bills This Week" files: one XML file per week.

The address, read from docs.house.gov on Dec 8, 2026, is
https://docs.house.gov/billsthisweek/{YYYYMMDD}/{YYYYMMDD}.xml, named for the Monday the week starts.
Files go back to the 115th Congress (the week of March 6, 2017 was read). The file says it is public domain.
Each item sits in a category: suspension of the rules, pursuant to a rule, or simply may be considered.
"""

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.etree import ElementTree

from votes.files import fetch, fetch_each, pack

KEY = "house_schedule"
CATEGORIES = {
    "Items that may be considered under suspension of the rules": "suspension",
    "Items that may be considered pursuant to a rule": "rule",
    "Items that may be considered": "may_be_considered",
}
# Printed bill numbers with spaces and dots dropped: "H.J.Res. 12" reads as HJRES12.
BILL_NUMBER = re.compile(r"^(HR|HRES|HJRES|HCONRES|S|SRES|SJRES|SCONRES)(\d+)$")


@dataclass(frozen=True)
class FloorItem:
    item_id: str
    category: str  # suspension, rule or may_be_considered
    legis_num: str  # as printed: "H.R. 8481"
    bill_key: str | None  # 119-hr-8481; None when the item is not one bill, as "Senate Amendment to H.R. 1"
    floor_text: str
    added_at: datetime
    removed_at: datetime | None  # pulled from the week's schedule


@dataclass(frozen=True)
class FloorWeek:
    congress: int
    week_date: date
    items: tuple[FloorItem, ...]


def week_url(monday: date) -> str:
    stamp = monday.strftime("%Y%m%d")
    return f"https://docs.house.gov/billsthisweek/{stamp}/{stamp}.xml"


def read_week(xml: bytes) -> FloorWeek:
    root = ElementTree.fromstring(xml)
    if root.tag != "floorschedule":
        raise ValueError("not a House floor schedule file")
    congress = int(root.attrib["congress-num"])
    items = tuple(
        read_item(item, congress, CATEGORIES[category.attrib["type"]])
        for category in root.iterfind("category")
        for item in category.iterfind("floor-items/floor-item")
    )
    return FloorWeek(congress=congress, week_date=date.fromisoformat(root.attrib["week-date"]), items=items)


def read_item(item: ElementTree.Element, congress: int, category: str) -> FloorItem:
    legis_num = words(item.findtext("legis-num"))
    return FloorItem(
        item_id=item.attrib["id"],
        category=category,
        legis_num=legis_num,
        bill_key=bill_key(congress, legis_num),
        floor_text=words(item.findtext("floor-text")),
        added_at=datetime.fromisoformat(item.attrib["add-date"]),
        removed_at=datetime.fromisoformat(item.attrib["remove-date"]) if item.attrib.get("remove-date") else None,
    )


def words(text: str | None) -> str:
    return " ".join((text or "").split()).rstrip(".")


def bill_key(congress: int, printed: str) -> str | None:
    match = BILL_NUMBER.match(re.sub(r"[\s.]", "", printed).upper())
    return f"{congress}-{match[1].lower()}-{int(match[2])}" if match else None


def mondays(start: date, end: date) -> list[date]:
    first = start + timedelta(days=-start.weekday() % 7)
    return [first + timedelta(weeks=week) for week in range((end - first).days // 7 + 1)]


def fetch_weeks(start: date, end: date, folder: Path) -> Path | None:
    """Every week's file from the start through the end, saved as served and packed into one zip.

    Weeks already in the folder, as when last night's zip was restored there, are not fetched again.
    A week the House posted no file for (a recess) is skipped. None when no week had a file.
    """
    folder.mkdir(parents=True, exist_ok=True)

    def save(monday: date) -> Path:
        path = folder / f"{monday:%Y%m%d}.xml"
        body = fetch(week_url(monday))
        if body is not None:
            read_week(body)
            path.write_bytes(body)
        return path

    fetch_each([monday for monday in mondays(start, end) if not (folder / f"{monday:%Y%m%d}.xml").exists()], save)
    return pack(folder) if any(folder.glob("*.xml")) else None


def read_saved(raw_dir: Path) -> list[tuple[FloorWeek, str, str]]:
    """Every week saved, with the address it came from and the SHA-256 of the copy read. A week saved twice is read once."""
    paths: dict[str, Path] = {}
    for path in sorted(raw_dir.glob(f"*/{KEY}/*/*.xml")):
        paths.setdefault(path.stem, path)
    return [read_copy(stamp, path.read_bytes()) for stamp, path in sorted(paths.items())]


def read_copy(stamp: str, xml: bytes) -> tuple[FloorWeek, str, str]:
    monday = datetime.strptime(stamp, "%Y%m%d").date()
    return read_week(xml), week_url(monday), hashlib.sha256(xml).hexdigest()
