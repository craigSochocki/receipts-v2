"""A saved Congress.gov bill record read into the fields the bill card and the vote record use.

The CRS summary shown is the newest one (by its action date, then its update date). Its text comes as
HTML whose first paragraph is often just the bill's name in bold; the first sentence is read from the
first paragraph that isn't. The short title is the newest-stage one Congress.gov lists: as enacted, then
as passed, then as reported, then as introduced.
"""

import re
from dataclasses import dataclass
from datetime import date
from html import unescape

from bills.keys import BillKey

# Latest stage first. A Senate amendment can replace a House bill's text and name (H.R. 6500 passed the House as the
# "AGOA Extension Act" and was enrolled as the "Continuing Appropriations and Extensions Act, 2027"), so the enrolled and
# Senate-amended titles come before the House ones. "Placed on Calendar" titles repeat the House name and are not a stage.
SHORT_TITLE_STAGES = ("Enacted", "Enrolled", "Engrossed Amendment", "Passed", "Reported", "Introduced")
PARAGRAPH = re.compile(r"<p[^>]*>(.*?)</p>", re.DOTALL | re.IGNORECASE)
TAG = re.compile(r"<[^>]+>")
HEADING_ONLY = re.compile(r"\s*<(strong|b)>.*</\1>\s*", re.DOTALL | re.IGNORECASE)
# A sentence ends at . ! or ? before a capital, but not after a lone capital ("U.S. Postal Service").
SENTENCE_END = re.compile(r"(?<!\b[A-Z]\.)(?<=[.!?])\s+(?=[A-Z])")
CONGRESS_GOV_TYPES = {
    "hr": "house-bill", "s": "senate-bill", "hjres": "house-joint-resolution",
    "sjres": "senate-joint-resolution", "hconres": "house-concurrent-resolution",
    "sconres": "senate-concurrent-resolution", "hres": "house-resolution", "sres": "senate-resolution",
}


@dataclass(frozen=True)
class Bill:
    key: BillKey
    title: str  # Congress.gov's display title
    short_title: str | None
    summary_text: str | None  # the newest CRS summary, as plain text
    summary_first_sentence: str | None
    summary_as_of: date | None  # the action date the summary describes
    summary_version: str | None  # CRS's version code; a new one sends a reviewed line back to review
    policy_area: str | None
    sponsor_bioguide_id: str | None
    cosponsor_count: int
    introduced_on: date | None
    latest_action_on: date | None
    latest_action: str | None
    update_date: str  # as Congress.gov lists it
    congressgov_url: str


def read_bill(key: BillKey, response: dict) -> Bill:
    bill = response["bill"]
    summary = newest_summary(response.get("summaries") or [])
    text = plain_text(summary["text"]) if summary else None
    sponsors = bill.get("sponsors") or []
    latest = bill.get("latestAction") or {}
    return Bill(
        key=key,
        title=bill["title"],
        short_title=short_title(response.get("titles") or []),
        summary_text=text,
        summary_first_sentence=first_sentence(summary["text"]) if summary else None,
        summary_as_of=day(summary.get("actionDate")) if summary else None,
        summary_version=summary.get("versionCode") if summary else None,
        policy_area=(bill.get("policyArea") or {}).get("name"),
        sponsor_bioguide_id=sponsors[0].get("bioguideId") if sponsors else None,
        cosponsor_count=int((bill.get("cosponsors") or {}).get("count") or 0),
        introduced_on=day(bill.get("introducedDate")),
        latest_action_on=day(latest.get("actionDate")),
        latest_action=latest.get("text"),
        update_date=bill["updateDate"],
        congressgov_url=congressgov_url(key),
    )


def newest_summary(summaries: list[dict]) -> dict | None:
    with_text = [summary for summary in summaries if summary.get("text")]
    return max(with_text, key=lambda s: (s.get("actionDate") or "", s.get("updateDate") or ""), default=None)


def short_title(titles: list[dict]) -> str | None:
    """The bill's own short title at its latest stage. Titles typed "for portions of this bill" name other bills whose
    text was folded in (H.R. 8800's defense bill lists two); they are not the bill's name."""
    for stage in SHORT_TITLE_STAGES:
        for title in titles:
            kind = title.get("titleType") or ""
            if kind.startswith("Short Title") and stage in kind and "for portions of this bill" not in kind:
                return title["title"]
    return None


def plain_text(html: str) -> str:
    paragraphs = PARAGRAPH.findall(html) or [html]
    return "\n\n".join(words for words in (clean(paragraph) for paragraph in paragraphs) if words)


def first_sentence(html: str) -> str | None:
    paragraphs = PARAGRAPH.findall(html) or [html]
    for paragraph in paragraphs:
        if HEADING_ONLY.fullmatch(paragraph):
            continue
        words = clean(paragraph)
        if words:
            return SENTENCE_END.split(words, maxsplit=1)[0]
    return None


def clean(html: str) -> str:
    return " ".join(unescape(TAG.sub("", html)).split())


def day(value: str | None) -> date | None:
    return date.fromisoformat(value[:10]) if value else None


def ordinal(number: int) -> str:
    suffix = "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def congressgov_url(key: BillKey) -> str:
    """The bill's page on Congress.gov, the address its own site uses."""
    kind = CONGRESS_GOV_TYPES[key.bill_type]
    return f"https://www.congress.gov/bill/{ordinal(key.congress)}-congress/{kind}/{key.number}"
