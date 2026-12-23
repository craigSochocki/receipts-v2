"""The card's question and note: each bill put as something a visitor can answer.

Craig, Dec 22, 2026, on the redesign prototype's cards: "I really like how the bills
were summarized in an easily understandable way. I need the prod receipt app to do
that." There a bill is one short question ("Ban members of Congress from buying
stocks?") and one short note under it. Yes always means the bill passes, so the
question lines up with the card's Support and Oppose.

Like the consequence headline (explainers.headline), both are fields of the
rendering: they are asked for in the same call through a suffix, so prompt.py's
bake-off template never changes; they pass gates; and they are held or published
with the rest. A rendering cached before they existed is asked for them once, and
keeps its own words when they arrive (generate.backfill). Amendment cards do not
have them yet.
"""

from explainers import gates

FIELDS = ("question", "note")

QUESTION_SUFFIX = """

Two more fields for this bill: `question` and `note`. They are the
first thing a voter reads, often the only thing, before saying whether
they support the bill. Put it the way you would to a neighbor.

`question`: the bill as one short yes-or-no question.

- Start with a plain verb and end with a question mark: "Ban members of
  Congress from buying stocks?" Do not start with "Should" or "Do you".
- Yes must mean the bill passes, and no must mean it fails.
- Aim for at most 12 words; never more than 18.
- Say what changes in real life, not what the bill does on paper. If it
  cancels a rule, name what the rule did: "Cancel the rule that limits
  overdraft fees at very large banks?"
- Say what the bill does instead of repeating its title. Titles are
  often written to persuade.
- For a massive bill, name its two or three largest changes.

`note`: one or two short sentences, at most 30 words in all, with the
one or two facts a voter most needs in order to answer: who it covers,
how much, until when, or an important limit or exception. It must add
to the question, not repeat it.

For both fields:

- Every rule above still applies: only facts in the source text, exact
  numbers, no jargon, neutral words. Do not hint at the right answer,
  predict results, or give either side's argument.
- Keep limits that change the meaning. If the bill covers only some
  people, some banks, or some years, do not write as if it covers all.
- If the bill does several unrelated things, ask about the largest and
  mention another in the note.

Examples, each from its bill's source:

- "Ban members of Congress from buying stocks?" / "It covers members,
  their spouses and dependent children, and requires public notice
  before they sell."
- "Cancel the rule that limits overdraft fees at very large banks?" /
  "The rule held big banks to a low overdraft fee, or made them give
  loan-style disclosures."
- "Permanently put fentanyl look-alike drugs in the most restricted
  category?" / "Offenses would carry the same penalties as for drugs
  similar to fentanyl."

Return `question` and `note` as two more JSON keys alongside the ones
named above. Before returning, check both against every rule here.
"""

QUESTION_MAX_WORDS = 18
QUESTION_MAX_CHARS = 130
NOTE_MAX_WORDS = 30
# Openers that mean the line is not a verb-first question.
NOT_VERBS = {
    "should", "shall", "do", "does", "did", "will", "would", "can", "could", "is", "are",
    "the", "a", "an", "this", "that", "it", "if", "what", "who", "how", "why",
}  # fmt: skip


def missing(rendering: dict) -> bool:
    """A rendering made before the card asked a question."""
    return any(field not in rendering for field in FIELDS)


def check_question(rendering: dict, source_text: str) -> list[str]:
    """Why this question and note may not publish; empty means they pass. Shape,
    length and the shared language checks only: whether the question is true to the
    bill is a judgment, and stays with flag-and-fix like the rest."""
    question, note = rendering.get("question"), rendering.get("note")
    if not (isinstance(question, str) and question.strip()):
        return ["question must be non-empty text"]
    if not (isinstance(note, str) and note.strip()):
        return ["note must be non-empty text"]
    failures: list[str] = []
    if gates.words(question) > QUESTION_MAX_WORDS or len(question) > QUESTION_MAX_CHARS:
        failures.append(
            f"question must be at most {QUESTION_MAX_WORDS} words and {QUESTION_MAX_CHARS} characters"
        )
    if not question.strip().endswith("?") or len(gates.sentences(question)) != 1:
        failures.append("question must be one sentence ending in a question mark")
    if question.split()[0].strip("“\"'").lower() in NOT_VERBS:
        failures.append("question must open with a plain verb")
    if len(gates.sentences(note)) > 2 or gates.words(note) > NOTE_MAX_WORDS:
        failures.append(f"note must be 1-2 sentences of at most {NOTE_MAX_WORDS} words")
    if "?" in note:
        failures.append("note must not ask a question")
    failures += gates._language_failures(f"{question} {note}", source_text)
    return failures
