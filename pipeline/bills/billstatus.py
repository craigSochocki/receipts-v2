"""A GovInfo Bill Status file read into the same Bill a Congress.gov record reads into.

GovInfo's user guide (github.com/usgpo/bill-status) names some elements differently from the files that
follow Congress.gov's newer layout (billNumber or number, lastAction or latestAction, summaries' items
or summary elements), so each detail is read from whichever the file has. Summaries, titles and the
Congress.gov address are worked out as bills.read does for Congress.gov's records.
"""

from xml.etree import ElementTree

from bills.keys import TYPES, BillKey
from bills.read import (
    Bill,
    congressgov_url,
    day,
    first_sentence,
    newest_summary,
    plain_text,
    short_title,
)


def read_billstatus(xml: bytes) -> Bill:
    bill = ElementTree.fromstring(xml).find("bill")
    if bill is None:
        raise ValueError("no bill element")
    key = BillKey(
        int(text(bill, "congress") or ""),
        (text(bill, "type", "billType") or "").lower(),
        int(text(bill, "number", "billNumber") or ""),
    )
    if key.bill_type not in TYPES:
        raise ValueError(f"bill type {key.bill_type!r}")
    titles = [{child.tag: child.text or "" for child in item} for item in bill.findall("titles/item")]
    summary = newest_summary(summaries(bill))
    latest = first(bill, "latestAction", "lastAction")
    return Bill(
        key=key,
        title=text(bill, "title") or display_title(titles) or "",
        short_title=short_title(titles),
        summary_text=plain_text(summary["text"]) if summary else None,
        summary_first_sentence=first_sentence(summary["text"]) if summary else None,
        summary_as_of=day(summary.get("actionDate")) if summary else None,
        summary_version=summary.get("versionCode") if summary else None,
        policy_area=text(bill, "policyArea/name", "subjects/policyArea/name", "primarySubject/name"),
        sponsor_bioguide_id=text(bill, "sponsors/item/bioguideId", "sponsors/item/identifiers/bioguideId"),
        cosponsor_count=cosponsor_count(bill),
        introduced_on=day(text(bill, "introducedDate")),
        latest_action_on=day(text(latest, "actionDate")) if latest is not None else None,
        latest_action=text(latest, "text") if latest is not None else None,
        update_date=text(bill, "updateDate") or "",
        congressgov_url=congressgov_url(key),
    )


def read_billstatus_amendments(xml: bytes) -> tuple[BillKey, list[dict]]:
    """The bill's key and its amendment items, which read_billstatus discards.

    Each item carries the amendment's number as GovInfo numbers it (the H.Amdt. or
    S.Amdt. number), its official description (House amendments) and purpose, and the
    recorded votes the item itself claims. The recorded votes are the bridge to the
    project's amendments: the House Clerk's amendment number is a different numbering
    from the H.Amdt. number, so items join to roll calls, never to amendment numbers.
    """
    bill = ElementTree.fromstring(xml).find("bill")
    if bill is None:
        raise ValueError("no bill element")
    key = BillKey(
        int(text(bill, "congress") or ""),
        (text(bill, "type", "billType") or "").lower(),
        int(text(bill, "number", "billNumber") or ""),
    )
    items = []
    for item in bill.findall("amendments/item"):
        votes = [
            {
                "chamber": text(vote, "chamber") or "",
                "session": int(text(vote, "sessionNumber") or 0),
                "roll_number": int(text(vote, "rollNumber") or 0),
            }
            for vote in item.findall("actions/item/recordedVotes/recordedVote")
        ]
        items.append(
            {
                "number": text(item, "number") or "",
                "type": text(item, "type") or "",
                "description": text(item, "description"),
                "purpose": text(item, "purpose"),
                "votes": votes,
            }
        )
    return key, items


def first(element: ElementTree.Element, *paths: str) -> ElementTree.Element | None:
    return next((found for path in paths if (found := element.find(path)) is not None), None)


def text(element: ElementTree.Element, *paths: str) -> str | None:
    """The first of the paths' text the element has, stripped; None when none has any."""
    for path in paths:
        found = element.find(path)
        if found is not None and found.text and found.text.strip():
            return found.text.strip()
    return None


def summaries(bill: ElementTree.Element) -> list[dict]:
    """Each CRS summary as a dict of its child elements' text, in either layout."""
    container = bill.find("summaries")
    if container is None:
        return []
    return [
        {child.tag: child.text or "" for child in element}
        for element in container.iter()
        if element.find("text") is not None and element.find("versionCode") is not None
    ]


def cosponsor_count(bill: ElementTree.Element) -> int:
    count = text(bill, "cosponsors/count")
    if count is not None:
        return int(count)
    return sum(text(item, "sponsorshipWithdrawnDate") is None for item in bill.findall("cosponsors/item"))


def display_title(titles: list[dict]) -> str | None:
    return next((title["title"] for title in titles if title.get("titleType", "").startswith("Display Title")), None)
