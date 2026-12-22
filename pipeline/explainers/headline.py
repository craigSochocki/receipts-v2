"""Consequence headlines for undo-style resolutions with no short title.

Craig's design, Dec 21, 2026: a Congressional Review Act disapproval's
official title is a formula hundreds of characters long, and even the
deterministic rewrite of it fills a phone screen. For those bills — and
for national-emergency terminations, the other undo formula — the card's
headline states the bill's direct consequence for regular people instead:
"Allow coal leasing in eastern Montana". The perspective is working-class
by Craig's rule: the line looks at how the bill lands on a person who
works for a living. The guardrail he approved with it: direct effect
only, neutral verbs, no downstream or contested claims — the perspective
chooses which true, source-supported effect leads, and never adds one.

The headline is part of the rendering, not a separate artifact: it rides
the same generation call (HEADLINE_SUFFIX, appended for eligible bills
only, the way the reviewer's guidance suffix rides a guided bill's
prompt — prompt.py's bake-off template itself never changes), passes the
gates with the rest, and is held or published with it. A bill whose
explainer is held or absent gets no headline; the site falls back to the
deterministic title rewrite.
"""

import re

from explainers import gates

# The undo formulas, in every form the published titles use — including
# "Providing congressional disapproval" with no "for", the variant the
# site's first rewriter missed (H.J.Res. 89, 87 and 88).
CRA_FORMS = (
    re.compile(
        r"providing (?:for )?congressional disapproval under chapter 8 of title 5", re.IGNORECASE
    ),
    re.compile(r"disapproving the rule submitted by", re.IGNORECASE),
    re.compile(r"disapproving the action of the District of Columbia Council", re.IGNORECASE),
)
EMERGENCY_FORM = re.compile(r"terminating the national emergency", re.IGNORECASE)
AGENCY = re.compile(r"rule submitted by (?:the )?(.+?) relating to", re.IGNORECASE)


def undo_kind(title: str) -> str | None:
    """Which undo formula a title is written in: "cra", "emergency", or neither."""
    if any(form.search(title) for form in CRA_FORMS):
        return "cra"
    if EMERGENCY_FORM.search(title):
        return "emergency"
    return None


def agency_of(title: str) -> str | None:
    """The agency whose rule a CRA title disapproves, in the title's own words."""
    if "District of Columbia Council" in title:
        return "District of Columbia Council"
    found = AGENCY.search(title)
    return found.group(1) if found else None


def eligible(title: str, short_title: str | None) -> bool:
    """A headline is generated only for a bill with no short title of its
    own whose official title is an undo formula."""
    return short_title is None and undo_kind(title) is not None


# Appended to an eligible bill's prompt at batch-build time only, like
# generate.GUIDANCE_SUFFIX: the v2 template in prompt.py stays
# byte-identical, and an ineligible bill's prompt never carries this.
HEADLINE_SUFFIX = """

One more field for this bill: `headline`.

This bill has no short title of its own, and its official title is a
formula. In `headline`, state the bill's direct consequence if it
passes — what changes in the world, not what the bill mechanically
does:

- A verb-first fragment, no subject, no ending period. Aim for at
  most 9 words; never more than 12.
- Direct effect only, from the source text. Neutral verbs (allow,
  end, raise, lower, block, restore, let, keep). No downstream
  speculation: no jobs created or lost, no growth, no safety
  outcomes beyond the direct effect itself.
- Take the working-class perspective: ask what changes for a person
  who works for a living — their pay, their bills and fees, their
  rent, their health, the air and water where they live, or the
  services they rely on — and lead with that effect when the source
  supports one. The perspective chooses which true effect leads; it
  never adds an effect the source does not support. When no such
  effect is in the source, state the direct effect plainly.
- No actor names unless the source makes the actor the mechanism.

Examples, each from its bill's source: a resolution cancelling a land rule that closed eastern Montana to coal leasing — "Allow coal leasing in eastern Montana". A resolution revoking the waiver that let California set stricter vehicle pollution standards — "Block California's stricter vehicle pollution standards". A resolution cancelling a rule that capped how much big banks could charge in overdraft fees — "Let big banks keep charging higher overdraft fees". A resolution cancelling efficiency standards for gas water heaters — "Allow less-efficient gas water heaters".

Return `headline` as a fifth JSON key alongside the four the format
above names. Before returning, check it against every rule above
the way you check the other fields.
"""

MAX_WORDS = 12
MAX_CHARS = 80
# The neutral verbs a headline may open with (the prompt's list, plus the
# plain verbs of the same kind a direct effect is stated with).
VERBS = {
    "allow", "end", "raise", "lower", "block", "restore", "let", "keep",
    "cut", "ban", "stop", "lift", "drop", "extend", "reopen", "return",
    "require", "limit", "open", "close", "give", "take", "set", "make",
    "free", "protect", "expand", "shrink", "delay", "speed",
}


def check_headline(headline: object, source_text: str) -> list[str]:
    """Why this headline may not publish; empty means it passes. The caps
    and the verb-first shape are mechanical, and the shared language
    checks (banned jargon, no number the source does not state) apply
    to the headline the way they apply to every other field."""
    if not isinstance(headline, str) or not headline.strip():
        return ["headline must be non-empty text"]
    text = headline.strip()
    failures: list[str] = []
    if gates.words(text) > MAX_WORDS or len(text) > MAX_CHARS:
        failures.append(f"headline must be at most {MAX_WORDS} words and {MAX_CHARS} characters")
    if text.endswith("."):
        failures.append("headline must be a fragment, with no ending period")
    first = re.sub(r"[^A-Za-z]", "", text.split()[0]).lower()
    if first not in VERBS:
        failures.append("headline must open with a plain verb stating the direct effect")
    failures += gates._language_failures(text, source_text)
    return failures
