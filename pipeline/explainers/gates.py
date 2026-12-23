"""The plain-language gates a rendering must pass before it can publish.

Craig's call, Dec 19, 2026: automated checks at generation time, failures held
unpublished for the review queue, passes published unreviewed. The gates are
mechanical on purpose — shape, sentence and word caps from the v2 prompt, the
prompt's banned-jargon list, and every number in the rendering present in the
source text. They cannot judge whether a fact was invented; that stays with the
flag-and-fix path in the review queue (PLAIN_ENGLISH.md).

The massive treatment has its own gates below (check_massive): the same
discipline fitted to the main-pieces shape the v2 prompt specifies for it.
A piece's substance is checked by shape — one sentence, long enough to name
who and what — plus the numbers rule; whether a piece names the right
specifics is a faithfulness judgment, and stays with flag-and-fix like the
rest. Normal and fallback renderings share the check above: the prompt
gives the two treatments one shape, so one check serves both, against
whichever source text the rendering was made from.
"""

import re

NOT_AVAILABLE = (
    "Not available yet — the official source does not say enough to explain this bill plainly."
)
NOT_AVAILABLE_AMENDMENT = (
    "Not available yet — the official source does not say enough to explain this amendment plainly."
)
FIELDS = ("plain_english", "if_it_passes", "short_line", "main_pieces")
EXTRA_FIELDS = {"headline", "question", "note"}
# The v2 prompt's rule 4 list, in the forms a rendering might use.
BANNED_JARGON = (
    "rescinds",
    "rescinded",
    "rescission",
    "rescissions",
    "unobligated",
    "appropriations",
    "appropriation",
    "reconciliation",
    "statutory",
    "pursuant to",
    "notwithstanding",
    "hereinafter",
    "fiscal year",
    "joint resolution",
    "congressional review act",
)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“])")
INITIALS = re.compile(r"\b(?:[A-Z]\.)+")


def sentences(text: str) -> list[str]:
    """The sentences in a field; an abbreviation like U.S. does not end one."""
    protected = INITIALS.sub(lambda match: match.group().replace(".", "\x01"), text.strip())
    return [part.replace("\x01", ".") for part in SENTENCE_END.split(protected) if part]


def words(text: str) -> int:
    return len(text.split())


def numbers(text: str) -> set[str]:
    """Every number a text states, commas dropped: $2,200 and 2200 are one number."""
    return {match.replace(",", "") for match in NUMBER.findall(text)}


def _language_failures(text: str, source_text: str) -> list[str]:
    """The checks every treatment shares: no banned jargon, and no number the
    source text does not state."""
    failures: list[str] = []
    for term in BANNED_JARGON:
        if re.search(rf"\b{re.escape(term)}\b", text.lower()):
            failures.append(f"banned jargon: {term}")
    for number in sorted(numbers(text) - numbers(source_text)):
        failures.append(f"number not in the source text: {number}")
    return failures


def _passes_failures(passes: str) -> list[str]:
    failures: list[str] = []
    if not passes.startswith("If it passes:"):
        failures.append('if_it_passes must start with "If it passes:"')
    if len(sentences(passes)) > 2 or words(sentences(passes)[0]) > 30:
        failures.append(
            "if_it_passes must be one sentence of at most 30 words, plus at most one more"
        )
    return failures


def _short_failures(short: str) -> list[str]:
    if len(sentences(short)) != 1 or words(short) > 20:
        return ["short_line must be one sentence of at most 20 words"]
    return []


def _shape(rendering: object) -> str | None:
    """Why this is not a rendering object at all, or None when it is one.

    A headline (explainers.headline) and the card's question and note
    (explainers.question) may ride along as extra keys; generate.route
    checks them itself before anything publishes."""
    if not isinstance(rendering, dict) or set(rendering) - EXTRA_FIELDS != set(FIELDS):
        return f"not a JSON object with exactly the fields {', '.join(FIELDS)}"
    return None


def check(rendering: object, source_text: str) -> list[str]:
    """Why this normal-treatment rendering may not publish; empty means it passes."""
    shape = _shape(rendering)
    if shape is not None:
        return [shape]
    assert isinstance(rendering, dict)
    failures: list[str] = []
    plain = rendering["plain_english"]
    passes, short = rendering["if_it_passes"], rendering["short_line"]
    if not all(isinstance(field, str) and field.strip() for field in (plain, passes, short)):
        failures.append("plain_english, if_it_passes and short_line must be non-empty text")
    if rendering["main_pieces"] is not None:
        failures.append("main_pieces must be null for a normal bill")
    if failures:
        return failures
    if not 1 <= len(sentences(plain)) <= 2 or words(plain) > 60:
        failures.append("plain_english must be 1-2 sentences of at most 60 words")
    failures += _passes_failures(passes)
    failures += _short_failures(short)
    failures += _language_failures(f"{plain} {passes} {short}", source_text)
    return failures


# The v2 prompt's massive shape: 5-10 pieces, one sentence of at most 35 words
# each. A piece under 5 words cannot name who a change applies to, which
# program, and what kind of change it is — the prompt's own bar for a piece —
# so the floor stands in for substance the way the caps stand in for brevity.
PIECES_MIN, PIECES_MAX = 5, 10
PIECE_MAX_WORDS = 35
PIECE_MIN_WORDS = 5


def check_massive(rendering: object, source_text: str) -> list[str]:
    """Why this massive-treatment rendering may not publish; empty means it passes."""
    shape = _shape(rendering)
    if shape is not None:
        return [shape]
    assert isinstance(rendering, dict)
    failures: list[str] = []
    plain = rendering["plain_english"]
    passes, short = rendering["if_it_passes"], rendering["short_line"]
    if not all(isinstance(field, str) and field.strip() for field in (plain, passes, short)):
        failures.append("plain_english, if_it_passes and short_line must be non-empty text")
    pieces = rendering["main_pieces"]
    if not isinstance(pieces, list) or not pieces:
        failures.append("main_pieces must be a list of the bill's main pieces for a massive bill")
        return failures
    if failures:
        return failures
    if not 1 <= len(sentences(plain)) <= 2 or words(plain) > 50:
        failures.append("plain_english must be 1-2 sentences of at most 50 words")
    failures += _passes_failures(passes)
    failures += _short_failures(short)
    if not PIECES_MIN <= len(pieces) <= PIECES_MAX:
        failures.append(f"main_pieces must list {PIECES_MIN}-{PIECES_MAX} pieces")
    for index, piece in enumerate(pieces, start=1):
        if not isinstance(piece, str) or not piece.strip():
            failures.append(f"main_pieces {index} must be non-empty text")
            continue
        if len(sentences(piece)) != 1 or words(piece) > PIECE_MAX_WORDS:
            failures.append(f"main_pieces {index} must be one sentence of at most {PIECE_MAX_WORDS} words")
        elif words(piece) < PIECE_MIN_WORDS:
            failures.append(f"main_pieces {index} is too thin to name a specific piece")
    if len(set(pieces)) != len(pieces):
        failures.append("main_pieces must not repeat a piece")
    text = " ".join([plain, passes, short, *(piece for piece in pieces if isinstance(piece, str))])
    failures += _language_failures(text, source_text)
    return failures


AMENDMENT_FIELDS = ("plain_english", "short_line")


def check_amendment(rendering: object, source_text: str) -> list[str]:
    """Why this amendment rendering may not publish; empty means it passes.

    The amendment shape is the bill shape minus the parts an amendment does
    not have: no if-it-passes (the vote is on the amendment, not the bill)
    and no main pieces. The discipline is the same: the caps the amendment
    prompt states, no banned jargon, and no number the amendment's official
    description or purpose does not state.
    """
    if not isinstance(rendering, dict) or set(rendering) != set(AMENDMENT_FIELDS):
        return [f"not a JSON object with exactly the fields {', '.join(AMENDMENT_FIELDS)}"]
    failures: list[str] = []
    plain, short = rendering["plain_english"], rendering["short_line"]
    if not all(isinstance(field, str) and field.strip() for field in (plain, short)):
        failures.append("plain_english and short_line must be non-empty text")
        return failures
    if not 1 <= len(sentences(plain)) <= 2 or words(plain) > 60:
        failures.append("plain_english must be 1-2 sentences of at most 60 words")
    failures += _short_failures(short)
    failures += _language_failures(f"{plain} {short}", source_text)
    return failures
