"""The statements on a saved campaign page: each paragraph, list item or heading's text, word for word.

A promise is quoted exactly, so each block keeps the page's own words with only spacing tidied.
Menus, headers, footers, forms and scripts are skipped, as are blocks too short to say anything
(a link label, a button). A block that repeats on a site's other pages (a footer line, a sign-up
pitch) is kept once, from the first page it appears on.
"""

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from statements.live_pages import KEY, SavedPage

BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "td", "dd"}
SKIPPED_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "form", "button", "select", "svg", "template"}
# Tags with no closing tag; they never hold text, so they don't change the depth below.
EMPTY_TAGS = {"br", "img", "input", "meta", "link", "hr", "wbr", "source", "area", "base", "col", "embed", "track"}
MIN_WORDS = 6


@dataclass(frozen=True)
class Statement:
    statement_id: str  # SHA-256 of the candidate and the exact text, so the same words keep one ID
    candidate_id: str
    site: str
    page_url: str  # the address served
    block_number: int  # its place on the page, from 1
    exact_text: str
    page_sha256: str
    saved_at: str


class Blocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self.skipping = 0
        self.open_blocks = 0
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in EMPTY_TAGS:
            if tag == "br":
                self.text.append(" ")
            return
        if tag in SKIPPED_TAGS:
            self.skipping += 1
        elif tag in BLOCK_TAGS:
            self.flush()
            self.open_blocks += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in SKIPPED_TAGS:
            self.skipping = max(self.skipping - 1, 0)
        elif tag in BLOCK_TAGS:
            self.flush()
            self.open_blocks = max(self.open_blocks - 1, 0)

    def handle_data(self, data: str) -> None:
        if not self.skipping and self.open_blocks:
            self.text.append(data)

    def flush(self) -> None:
        text = " ".join("".join(self.text).split())
        if len(text.split()) >= MIN_WORDS:
            self.blocks.append(text)
        self.text = []

    def close(self) -> None:
        super().close()
        self.flush()


def blocks(html: bytes) -> list[str]:
    parser = Blocks()
    parser.feed(html.decode("utf-8", errors="replace"))
    parser.close()
    return parser.blocks


def statement_id(candidate_id: str, text: str) -> str:
    return hashlib.sha256(f"{candidate_id}\n{text}".encode()).hexdigest()


def site_statements(index: Path) -> Iterator[Statement]:
    """Every statement on one site's saved pages, each text once, in page order."""
    candidate_id, site = index.stem.split("_", 1)
    seen = set()
    for page in (SavedPage(**row) for row in json.loads(index.read_text())):
        for number, text in enumerate(blocks((index.parent / page.file).read_bytes()), start=1):
            if text in seen:
                continue
            seen.add(text)
            yield Statement(
                statement_id(candidate_id, text), candidate_id, site, page.served_url, number,
                text, page.sha256, page.saved_at,
            )


def read_saved(raw_dir: Path) -> Iterator[Statement]:
    for index in sorted(raw_dir.glob(f"*/{KEY}/*/*.json")):
        yield from site_statements(index)
