"""The plain-language gates a rendering must pass before it can publish.

Craig's call, Dec 19, 2026: automated checks at generation time, failures held
unpublished for the review queue, passes published unreviewed. The gates are
mechanical on purpose — shape, sentence and word caps from the v2 prompt, the
prompt's banned-jargon list, and every number in the rendering present in the
source text. They cannot judge whether a fact was invented; that stays with the
flag-and-fix path in the review queue (PLAIN_ENGLISH.md).

Only the normal treatment is gated here; massive and fallback renderings get
their gates with their slices.
"""

import re

NOT_AVAILABLE = (
    "Not available yet — the official source does not say enough to explain this bill plainly."
)
FIELDS = ("plain_english", "if_it_passes", "short_line", "main_pieces")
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


def check(rendering: object, source_text: str) -> list[str]:
    """Why this rendering may not publish, as plain reasons; empty means it passes."""
    if not isinstance(rendering, dict) or set(rendering) != set(FIELDS):
        return [f"not a JSON object with exactly the fields {', '.join(FIELDS)}"]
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
    if not passes.startswith("If it passes:"):
        failures.append('if_it_passes must start with "If it passes:"')
    if len(sentences(passes)) > 2 or words(sentences(passes)[0]) > 30:
        failures.append(
            "if_it_passes must be one sentence of at most 30 words, plus at most one more"
        )
    if len(sentences(short)) != 1 or words(short) > 20:
        failures.append("short_line must be one sentence of at most 20 words")
    text = f"{plain} {passes} {short}".lower()
    for term in BANNED_JARGON:
        if re.search(rf"\b{re.escape(term)}\b", text):
            failures.append(f"banned jargon: {term}")
    for number in sorted(numbers(text) - numbers(source_text)):
        failures.append(f"number not in the source text: {number}")
    return failures
