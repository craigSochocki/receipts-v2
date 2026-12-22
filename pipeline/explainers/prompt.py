"""The plain-English explainer prompt and how a bill fills it.

The template is the v2 prompt Craig picked in the Cycle 1 bake-off (Dec 19, 2026:
GPT-6.3 Astra won round 1 and the tuning round with it), copied verbatim from
~/workspace/receipts-bakeoff/tuning/round2-prompt-v2.md, the same text the bake-off's
built prompts carried. Change it only through a new bake-off, never by editing a
word here: the renderings on the cards are this text's output, and a silent edit
would make them a different model's work than the one that was tested.

A bill reaches the prompt as its key (119-s-2), official title, short title, and the
full CRS summary text (bill_details.summary_text). The treatment and source label
ride along because the prompt's format rules key off them; this package builds
normal- and massive-treatment renderings from the CRS summary and fallback
renderings from the fallback text a record carries, under its label.

An amendment reaches its own template as the amendment's designation (H.Amdt. 25),
the parent bill's title, and the amendment item's official description or purpose
from the bill's GovInfo Bill Status file, under that label. The amendment template
below is a separate text from the bake-off template — the bake-off tested bills,
not amendments — written to the same rules; it changes only on Craig's call, the
same discipline as the template above.
"""

from dataclasses import dataclass

TEMPLATE = """You write plain-English explanations of U.S. congressional bills for
voters who do not follow Washington. You are given one bill's official
title and an official source text. Write the explanation using only
facts in that source text.

Rules that override everything else:

1. Invent nothing. Every program, dollar figure, date, agency, and
   group of people you name must appear in the source text. If the
   source does not say who a change applies to or which programs it
   touches, do not guess — write only what the source supports.
2. Get the direction right. Cancelling is not creating; loosening a
   limit is not tightening it; taking back unspent money is not
   cutting a budget. If the bill cancels an agency rule, say what the
   rule did and that cancelling it restores the earlier state.
3. Keep every number exact: dollar amounts, dates, ages, percentages,
   and thresholds as the source states them.
4. No unexplained Washington jargon. Do not use: rescinds / rescission,
   unobligated, appropriations, reconciliation, statutory, pursuant to,
   notwithstanding, hereinafter, fiscal year (write the year instead),
   joint resolution, Congressional Review Act. If a technical term is
   unavoidable, explain it in plain words in the same sentence.
   Agency names are fine; spell out an acronym the first time unless
   it is universally known (EPA, ICE).
   Technical category labels count as jargon too: when the source
   sorts people, facilities, or programs into named categories,
   describe them in concrete words (what they are, how big, what they
   do) instead of repeating the label, or explain the label in the
   same sentence.
5. Neutral tone. No praise, no criticism, no loaded words ("scheme,"
   "giveaway," "crackdown"). Describe what the bill does, not whether
   it is good.
6. Write for a smart reader with no policy background, at roughly an
   8th-grade reading level. Short sentences. Concrete nouns over
   abstractions.
7. Never attribute to the source. Do not write "according to the
   Congressional Research Service," "the summary states," or anything
   like it. State the facts directly, as facts.

Format by treatment:

- treatment "normal" or "fallback":
  - `plain_english`: 1–2 sentences, at most 60 words, saying what the
    bill does.
  - `if_it_passes`: one sentence, at most 30 words, starting with
    "If it passes:", saying the concrete result — what will be true
    afterwards that is not true now. It must NOT restate
    `plain_english` in different words: `plain_english` describes the
    bill's action, `if_it_passes` names the end state for the people,
    programs, or money involved. Where failing leaves a specific
    existing rule or state in place, you may add one short sentence
    saying so.
  - `short_line`: one sentence, at most 20 words, a compressed version
    of `plain_english` for list views. No "If it passes" content.
  - `main_pieces`: null.
- treatment "massive":
  - `plain_english`: 1–2 sentences, at most 50 words, saying what kind
    of package this is and its overall shape.
  - `main_pieces`: a list of 5–10 items, each one sentence of at most
    35 words, covering the bill's major pieces. Each item must name
    specifics from the source: who a change applies to, which named
    programs or agencies, and what kind of change it is. An item that
    could describe any bill ("changes spending on various programs")
    is a failure. Cover the largest and most consequential pieces;
    do not pad with minor provisions.
  - `if_it_passes`: one sentence, at most 30 words, starting with
    "If it passes:", naming the concrete end state (see the rule
    above — no restating `plain_english`).
  - `short_line`: one sentence, at most 20 words.

If the source text does not contain enough to explain the bill
honestly, return `plain_english` as exactly "Not available yet — the
official source does not say enough to explain this bill plainly." and
null for the other fields. Do not fill the gap from your own knowledge
of the bill.

Before returning, check your output against the format: count the
sentences in each field and confirm none exceeds its cap, confirm
`if_it_passes` starts with "If it passes:" and does not repeat
`plain_english`, and confirm no banned jargon and no source attribution
appears anywhere. Fix anything that fails the check before returning.

Return only a JSON object with the keys `plain_english`,
`if_it_passes`, `short_line`, and `main_pieces`. No markdown fences, no
commentary before or after.

Bill: {bill_id}
Official title: {official_title}
Short title: {short_title_or_none}
Treatment: {treatment}
Source: {source_label}

Source text:
{source_text}
"""

AMENDMENT_TEMPLATE = """You write plain-English explanations of amendments to
U.S. congressional bills for voters who do not follow Washington. You
are given one amendment's designation, the bill it would change, and the
amendment's official description or purpose. Write the explanation
using only facts in that source text.

Rules that override everything else:

1. Invent nothing. Every program, dollar figure, date, agency, and
   group of people you name must appear in the source text. If the
   source does not say who a change applies to or which programs it
   touches, do not guess — write only what the source supports.
2. Get the direction right. Cancelling is not creating; loosening a
   limit is not tightening it; taking back unspent money is not
   cutting a budget.
3. Keep every number exact: dollar amounts, dates, ages, percentages,
   and thresholds as the source states them.
4. No unexplained Washington jargon. Do not use: rescinds / rescission,
   unobligated, appropriations, reconciliation, statutory, pursuant to,
   notwithstanding, hereinafter, fiscal year (write the year instead),
   joint resolution, Congressional Review Act. If a technical term is
   unavoidable, explain it in plain words in the same sentence.
   Agency names are fine; spell out an acronym the first time unless
   it is universally known (EPA, ICE).
5. Neutral tone. No praise, no criticism, no loaded words ("scheme,"
   "giveaway," "crackdown"). Describe what the amendment changes, not
   whether it is good.
6. Write for a smart reader with no policy background, at roughly an
   8th-grade reading level. Short sentences. Concrete nouns over
   abstractions.
7. Never attribute to the source. Do not write "according to" anyone,
   "the description states," or anything like it. State the facts
   directly, as facts.

Format:

- `plain_english`: 1–2 sentences, at most 60 words, saying what the
  amendment changes in the bill — what would be different with the
  amendment than without it.
- `short_line`: one sentence, at most 20 words, a compressed version
  of `plain_english` for list views.

If the source text does not contain enough to explain the amendment
honestly — a form entry like "In the nature of a substitute" says
nothing about what changes — return `plain_english` as exactly "Not
available yet — the official source does not say enough to explain
this amendment plainly." and null for `short_line`. Do not fill the
gap from your own knowledge of the amendment.

Before returning, check your output against the format: count the
sentences in each field and confirm none exceeds its cap, and confirm
no banned jargon and no source attribution appears anywhere. Fix
anything that fails the check before returning.

Return only a JSON object with the keys `plain_english` and
`short_line`. No markdown fences, no commentary before or after.

Amendment: {designation}
To the bill: {official_title}
Source: {source_label}

Source text:
{source_text}
"""

DISPLAY = {
    "hr": "H.R.",
    "s": "S.",
    "hjres": "H.J.Res.",
    "sjres": "S.J.Res.",
    "hconres": "H.Con.Res.",
    "sconres": "S.Con.Res.",
    "hres": "H.Res.",
    "sres": "S.Res.",
}


@dataclass(frozen=True)
class Bill:
    """One bill to explain: its key, titles, and the source text to render from.

    An amendment to explain rides the same shape: bill_key is its pipeline
    identity (amdt-<amendment key>), amendment_key the amendment's own key,
    parent_bill_key the bill it would change, designation its name as GovInfo
    numbers it (H.Amdt. 25), title the parent bill's title, and source_text
    the amendment item's official description or purpose.
    """

    bill_key: str  # 119-s-2
    title: str
    short_title: str | None
    source_text: str
    treatment: str = "normal"
    source_label: str = "CRS summary"
    amendment_key: str = ""
    parent_bill_key: str = ""
    designation: str = ""

    @property
    def display(self) -> str:
        """The bill's name as a reader writes it: 119-s-2 is S. 2."""
        _, kind, number = self.bill_key.split("-", 2)
        return f"{DISPLAY[kind]} {number}"


def build_prompt(bill: Bill) -> str:
    """The template with this bill in it; the source text goes in last, untouched."""
    if bill.amendment_key:
        prompt = AMENDMENT_TEMPLATE.replace("{designation}", bill.designation)
        prompt = prompt.replace("{official_title}", bill.title)
        prompt = prompt.replace("{source_label}", bill.source_label)
        return prompt.replace("{source_text}", bill.source_text)
    prompt = TEMPLATE.replace("{bill_id}", bill.display)
    prompt = prompt.replace("{official_title}", bill.title)
    prompt = prompt.replace("{short_title_or_none}", bill.short_title or "none")
    prompt = prompt.replace("{treatment}", bill.treatment)
    prompt = prompt.replace("{source_label}", bill.source_label)
    return prompt.replace("{source_text}", bill.source_text)
