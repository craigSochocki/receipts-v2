# Plain-English bills: a reading aid for the swipe and verdict cards

Design approved by Craig on Dec 18, 2026, in chat, worked through
example by example (six real cards from the published verdict data,
snapshot 2026-12-18: 262 cards, 234 bills and 28 amendments) with
every decision recorded below. **Status (Dec 21, 2026): built and
live for ordinary bills, and built for massive bills** — the
main-pieces treatment below, with its own gates; the review-queue
item kind in "Flag and fix" shipped the same day. The model bake-off picked GPT-6.3 Astra
with the v2 prompt; PRs 261–266 built generation (hash cache,
Batch API, $10/month hard stop, auto-gates), the nightly wiring,
the `explainers.json` publish slice and the site rendering, and
PR 267 fixed five lifecycle defects found in review. The first
production collect published 213 of 214 ordinary-bill cards (one
held on a format gate). Not yet built: the statements section — the design names the voices,
the sources and the selection rule, but no source pipeline for
statements about a specific bill exists in the project, and none
was invented to build the massive slice. The fallback generation
is built (Dec 21, 2026) — a no-summary bill renders from its own
text, or the document it acts on, under that label — and the bill
texts joined the fetch the same day: GovInfo's BILLS bulk files,
one zip per session and bill type, staged as each bill's newest
printing (stg_govinfo__bill_texts) and joined into the producer, so
the four no-summary cards now render from their own words. Acted-on
documents are still not fetched — no bulk source carries them — so
that half of the fallback waits. The amendment treatment is built
(Dec 21, 2026): an amendment card renders what the amendment
changes from the amendment's official description (House) or
purpose (Senate) in the parent bill's GovInfo Bill Status file,
labeled as such. The Bill Status item joins the amendment through
the recorded vote the item itself claims — never through amendment
numbers, since the House Clerk's amendment number and GovInfo's
H.Amdt. number are different numberings; on the 28 amendment cards
of snapshot 2026-12-21 every card's vote is claimed by exactly one
item and every item carries text, so all 28 amendments have a
rendering source. Amendment renderings are held by the same gates
and freeze in held.json like a bill's, but they are not filed into
the review queue, which is bill-keyed; amendment review is a later
slice, and an amendment card's rendering carries no flag button.
The rest of this note is the design record as
approved; README.md describes the cards as they stood before the
plain layer (official title, short title, and the Congressional
Research Service's first summary sentence).

## Why

A visitor meets the bills cold, on the swipe cards, and is asked to
rate them. What the card shows is written for insiders: "rescinds
specified unobligated funds", "providing for congressional
disapproval under chapter 8 of title 5", a CRS first sentence that
for a package bill says only that it "addresses agencies and
programs throughout the federal government". The glossary explains
terms and Learn teaches concepts, but nothing translates the
individual bill in front of the visitor. A visitor who cannot tell
what a bill does cannot rate it, and the verdict built on those
ratings is worth less.

## The rule that does not move

The official text never moves and is never edited. A plain-English
rendering sits under the official title, labeled as a rendering,
with the official title and summary one tap away. A rendering is a
reading aid, never a replacement record and never a fact source
for anything else: not the verdict, not the evidence pages, not
the ask box. Renderings are generated only from official sources
(below), published unreviewed, and correctable after the fact
through the review queue (below) — the same call Craig made on
Dec 9, 2026 for the Learn roll-call translations.

## Format (decided)

- An ordinary bill: one or two plain sentences saying what the
  bill does, then an "If it passes:" line saying what changes.
- A massive bill (next section) replaces the single sentence with
  a main-pieces list.
- The short plain line (without "If it passes") also rides under
  the title in the "Your ratings" list and in the verdict reasons,
  so the record a visitor judged is the record they see afterward.
  Member pages and Explore are not in this pass.

## Consequence headlines (decided Dec 21, 2026)

Some bills have no short title, and their official title is a
formula: a Congressional Review Act disapproval runs 200–440
characters of "Providing for congressional disapproval under
chapter 8 of title 5…", and a national-emergency termination is
the same kind of formula. Even rewritten deterministically, the
title fills a phone screen (Craig's screenshot of H.J.Res. 89,
Dec 21, 2026). For those bills the card's headline is not a title
at all: it is the bill's **direct consequence for regular
people**, in Craig's words for the generation rule — the lines
"should look at how the bill impacts regular ppl. Take the
working class perspective when generating these."

- Eligibility: no official short title, and the official title
  matches an undo formula — a CRA disapproval in any of its forms
  (including "Providing congressional disapproval", with no "for",
  and "disapproving the rule submitted by…"), a District of
  Columbia Council disapproval, or a national-emergency
  termination. In the Dec 21, 2026 snapshot that is 30 of the 39
  cards with no short title. Everything else keeps its current
  title behavior.
- Shape: a verb-first fragment, no subject, no ending period,
  target at most 9 words, hard cap 12 words / 80 characters —
  "Allow coal leasing in eastern Montana", "Block California's
  stricter vehicle pollution standards", "Allow less-efficient
  gas water heaters".
- The guardrail Craig approved with the design: **direct effect
  only, neutral verbs, no downstream or contested claims** — no
  "creates jobs", no "poisons the water". The working-class
  perspective (pay, bills and fees, rent, health, the air and
  water where a person lives, the services they rely on) chooses
  *which* true, source-supported effect leads — e.g. a cancelled
  overdraft-fee cap leads with the fee, "Let big banks keep
  charging higher overdraft fees" — and never adds an effect.
- Discipline: the headline is a field of the rendering, made in
  the same generation call from the same source, under the same
  gates, held state and flag path. A headline that fails its
  gates holds the whole rendering. A bill whose rendering is
  held or absent gets **no** headline: its card falls back to
  the deterministic title rewrite (all CRA variants caught, the
  rule name cut at the first ";"), the mechanism rides in the
  card's kick line ("H.J.Res. 104 · Overturns a Bureau of Land
  Management rule"), and the full official title sits in the
  full-record fold, so nothing is hidden.

## The card asks a question (Craig, Dec 22, 2026)

Craig, on the redesign prototype's cards: "I really like how the
bills were summarized in an easily understandable way. I need the
prod receipt app to do that." So a bill card's face is now one short
question and one short note, such as "Ban members of Congress from
buying stocks?" with "It covers members, their spouses and dependent
children, and requires public notice before they sell."

- Yes always means the bill passes, so the question matches the
  Support and Oppose buttons.
- `question`: verb first, at most 18 words. `note`: at most 30 words,
  the facts a voter most needs to answer. Both come from the same
  source text under the same rules and gates as the rest.
- The bill's number and short title sit above the question. The
  longer rendering folds under "More on what it does", and the
  official title and summary stay in the full record.
- The question replaces the consequence headline on the card and in
  the ratings and verdict lists. The headline stays in the data as
  the fallback.
- Renderings already published are asked for the two fields once and
  keep their other words. That one-time pass goes out only as far as
  the month's $10 cap allows; the rest wait for a later batch.
- A question too vague to answer can be written by hand in
  `pipeline/explainers/question_edits.json`, with the reason. The row
  applies only while the bill's source text is the one it was written
  for, and deleting it brings the generated question back. The first
  four were written by Claude and okayed by Craig (Dec 23, 2026);
  three more (Dec 24, 2026) were written by Claude and await Craig's
  word.
- Not covered yet: amendment cards.

## Sources, in order (decided)

1. The CRS summary (GovInfo), full text — not only the first
   sentence the card carries today.
2. If there is no CRS summary, the bill's own official text.
3. If the text acts on another official document (an executive
   order, an agency rule), that document.

The card labels which source its rendering came from. Only when
all three fail does a card show "not available yet". A rendering
is never invented from a title alone. In the Dec 18 snapshot, 4 of
262 cards have no CRS summary; H.J.Res. 72 is one, and its own
text plus Executive Order 14193 (the document it terminates) gave
a better rendering than a summary would have.

## Massive bills (decided)

A bill is massive by structure, not by opinion: a reconciliation
bill, an omnibus or consolidated package, or a multi-agency
appropriations bill. By title and structure, about 29 of the 262
cards qualify. For these, the first CRS sentence is not a summary
of the bill (H.R. 1's full CRS summary of the public-law text runs
about 174,000 characters across 10 titles), so:

- The rendering is generated from the full summary and must name
  the specifics the summary itself contains: whose taxes change,
  which named programs are cut or increased, what kind of change
  each piece makes. A rendering that cannot name specifics from
  its source fails, like a missing summary.
- The approved shape (H.R. 1, pass 2, Dec 18): one intro sentence,
  then the main pieces as a short list — taxes, food assistance,
  Medicaid, new money, money taken back, energy, immigration,
  student loans, borrowing — each line traceable to a named
  section of the summary.

## What the President and the blocs said (decided)

A massive bill whose vote was also contested — closest chamber
margin under 5 points — carries a statements section below the
rendering:

- Voices: the President; the sponsor and majority leadership
  pushing the bill; majority-party dissenters or holdouts;
  minority leadership; and a distinct minority bloc where its
  argument differs from its own leadership's.
- A bloc appears only if it took a distinct, documented position.
  No invented symmetry: an empty slot is noted, not filled.
- Official sources only (Congressional Record, official .gov and
  White House statements and releases), exact quotes with links,
  each voice labeled with who they are and the role or bloc they
  speak from, equal treatment in space and placement.
- Statements are presented as their claims, never as facts, and
  never blended into the rendering itself.
- This is a new source for the project: the existing statements
  pipeline holds candidate campaign statements, not statements
  about a specific bill.

## Generation (decided)

- At pipeline time, once per bill, never in the visitor's browser.
- A rendering is cached under its bill key plus a hash of the
  exact source text it was made from. It regenerates only when
  that source text changes in a nightly snapshot, or when a
  correction lands through the review queue. Unchanged bills are
  never re-rendered, so wordings do not drift night to night.
- The model is not named here. It is chosen by testing candidates
  on the hard cards — the EPA major-sources disapproval (S.J.Res.
  31, the stress test in the worked examples) and a massive bill
  like H.R. 1 — and picking the one that stays faithful there.
  At 262 cards the dollar cost is small either way; accuracy on
  the hard cards is the criterion.
- A rendering that fails a plain-language check (length cap, a
  banned-jargon list: rescinds, unobligated, appropriations,
  reconciliation, statutory, and the like) falls back to today's
  presentation, never to a half-rendering.
- Amendment cards (28 of 262) render from the parent bill's plain
  English plus the amendment's own rendering — a short "what it
  changes" made from the amendment's official description or
  purpose in the bill's GovInfo Bill Status file, labeled as a
  rendering of that text (decided Dec 21, 2026, superseding the
  earlier plain-line-from-the-vote-file shape). Where the official
  text is empty of content ("In the nature of a substitute"), the
  model returns its not-available line and no rendering publishes;
  the card keeps showing the official text as the record.

## Flag and fix (decided)

The review queue is the correction path; its Dec 9 blocker (the
queue's screen file, review.json, 404ing in every snapshot) is
gone: snapshot 2026-12-18 serves it with 204 items. Bill
renderings join that queue as a new item kind, not a second
system. A visitor taps "This rendering looks wrong" on a card;
the queue receives the bill key and the exact rendering shown;
a corrected rendering approved in the queue replaces it
everywhere, and the correction stays visible in the queue's
record.

## Worked examples (approved Dec 18, 2026)

All from snapshot 2026-12-18, in rank order (both chambers first,
then closest margin, then latest vote).

1. **H.R. 1, One Big Beautiful Bill Act** (rank 1). Pass 1, from
   the first sentence only, was rejected as too vague for a bill
   this size. Pass 2, from the full summary with the main-pieces
   list above, approved.
2. **S. 2, Secure America Act** (rank 2). "This gives $70 billion
   to the border and immigration agencies — Homeland Security,
   Customs and Border Protection, and ICE — to spend through 2029
   on immigration enforcement and border security." Approved.
3. **H.J.Res. 130** (rank 3), a disapproval of the Bureau of Land
   Management's Buffalo Field Office rule. "This cancels a federal
   land rule for an area in Wyoming. The rule had said no federal
   coal there could be leased for mining in the future." Approved.
   39 of 262 cards are disapprovals of this form.
4. **H.R. 4, Rescissions Act of 2025** (rank 4). "This takes back
   money Congress already approved but that agencies have not
   spent yet — from the State Department, the foreign-aid agency
   (USAID), several smaller agencies, and the Corporation for
   Public Broadcasting." Approved.
5. **S.J.Res. 31** (rank 8), the EPA major-sources disapproval —
   the stress test, the easiest rendering in the set to get
   subtly wrong. Approved as rendered in the design chat; it is
   the case the flag-and-fix path exists for.
6. **H.J.Res. 72** (rank 64), no CRS summary. Pass 1 (no rendering
   at all) was rejected; pass 2, rendered from the bill's own text
   and Executive Order 14193, approved, and produced the source
   fallback rule above.

## Not in this pass

- Every published bill: swipe and verdict cards only (262).
- Member pages and Explore.
- Any change to the official title, short title, or CRS credit.
- Any use of a rendering as evidence, in scoring, or in the ask
  box.
