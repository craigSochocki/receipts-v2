"""A GovInfo bill text file (the BILLS bulk collection) read into a bill's own words.

Each file is one version of one bill — introduced, reported, engrossed, enrolled — printed in the
House and Senate's bill XML. A few files are a chamber's amendment printing (an amendment-doc,
the eah/eas files): filed under the bill's number, but their words amend the bill rather than
print it, so the reader refuses them by name (AmendmentPrinting) and the build leaves them out.
A version code can carry a digit (rfs2, a second printing of the same stage). The reader takes the key and version from the file's name
(BILLS-119hr72ih.xml), the stage from the root element, and the words from the body: the preamble
where a resolution has one, then each section the body holds at its top level, divisions and titles
walked through. A section's own words include anything it quotes.

Which version is a bill's text is the newest stage's, on the ladder bills.read uses for short
titles (enacted, enrolled, engrossed amendment, passed, reported, introduced), with a referred or
calendared printing ranked with introduced — its words are the other chamber's engrossed text,
which ranks on its own file. The stage is read from the file where the file names one and from
the version code where it doesn't (H.R. 1's printings name none). Ties go to the higher stage
count, then the later session, then the later version code, so the pick never depends on the
order files were read.
"""

import re
from dataclasses import dataclass
from xml.etree import ElementTree

from bills.keys import TYPES, BillKey

FILE_NAME = re.compile(r"BILLS-(\d+)([a-z]+)(\d+)([a-z0-9]+)\.xml")
BODIES = ("legis-body", "resolution-body")


class AmendmentPrinting(ValueError):
    """The file is a chamber's amendment printing (an amendment-doc), filed under the bill's
    number in the same zips. Its words amend the bill; they are not a printing of the bill."""


@dataclass(frozen=True)
class BillText:
    key: BillKey
    version: str  # the printing's code in the file name: ih, rs, eh, enr
    stage: str  # as the root element names it: Introduced-in-House, Engrossed-in-Senate
    stage_count: int
    session: int  # the session folder the file was saved under
    text: str  # the body's words as plain text


def read_bill_text(name: str, xml: bytes, session: int) -> BillText:
    match = FILE_NAME.fullmatch(name)
    if match is None:
        raise ValueError(f"file name {name!r}")
    congress, bill_type, number, version = match.groups()
    key = BillKey(int(congress), bill_type, int(number))
    if key.bill_type not in TYPES:
        raise ValueError(f"bill type {key.bill_type!r}")
    root = ElementTree.fromstring(xml)
    if root.tag == "amendment-doc":
        raise AmendmentPrinting(f"{name}: an amendment printing, not the bill's text")
    body = next((root.find(tag) for tag in BODIES if root.find(tag) is not None), None)
    if body is None:
        raise ValueError(f"{name}: no bill body")
    stage = root.get("legis-stage") or root.get("resolution-stage") or ""
    return BillText(
        key=key,
        version=version,
        stage=stage,
        stage_count=int(root.get("stage-count") or 0),
        session=session,
        text=plain_text(body),
    )


def plain_text(body: ElementTree.Element) -> str:
    blocks = []
    preamble = body.find("preamble")
    if preamble is not None:
        blocks.append(words(preamble))
    sections = list(top_sections(body))
    if sections:
        blocks.extend(words(section) for section in sections)
    elif preamble is None:
        blocks.append(words(body))
    return "\n\n".join(block for block in blocks if block)


def top_sections(element: ElementTree.Element):
    """The body's sections, walking through the divisions and titles that group them; a section
    inside a section (quoted text) rides its parent's words, so it is not yielded twice."""
    for child in element:
        if child.tag == "section":
            yield child
        else:
            yield from top_sections(child)


def words(element: ElementTree.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def stage_rank(stage: str) -> int:
    stage = stage.lower()
    if "enacted" in stage or "public-law" in stage:
        return 5
    if "enrolled" in stage:
        return 4
    if "engrossed-amendment" in stage:
        return 3
    if "engrossed" in stage:
        return 2
    if "reported" in stage:
        return 1
    return 0


# The same ladder read off the version code, for the printings that name no stage in the file
# (H.R. 1's name none). Amendment printings (eah, eas) never reach the ranking: the reader
# refuses them first.
VERSION_RANKS = {"pl": 5, "enr": 4, "eh": 2, "es": 2, "rh": 1, "rs": 1}


def rank(text: BillText) -> int:
    return max(stage_rank(text.stage), VERSION_RANKS.get(text.version, 0))


def newest(texts: list[BillText]) -> BillText:
    """One bill's text: the newest stage's printing of the ones read."""
    return max(
        texts,
        key=lambda text: (rank(text), text.stage_count, text.session, text.version),
    )


def latest_per_bill(texts: list[BillText]) -> dict[BillKey, BillText]:
    by_bill: dict[BillKey, list[BillText]] = {}
    for text in texts:
        by_bill.setdefault(text.key, []).append(text)
    return {key: newest(group) for key, group in by_bill.items()}
