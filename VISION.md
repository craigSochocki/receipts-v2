# The Receipts v2: Vision

## What this is

The Receipts shows the effect money has on politics, as a voter guide
for the 2028 elections. It starts with one job: every person in
Congress, and the money behind them, taken from FEC filings.

## Why a v2

The first version works. Its numbers are verified and public. But it
was built in layers: a Python pipeline, a from-scratch re-derivation
when the numbers were questioned, a dbt project on top, and each layer
stayed. The result does the job, but no one can hold the whole system
in their head, and code you cannot hold in your head is code you
cannot trust yourself to change.

V2 is the same job with the least machinery that can do it correctly.
One codebase, small enough to read in one sitting. Code that explains
itself: names that say what a thing is, small functions, comments only
where the code cannot speak, like an FEC quirk or a decision and who
made it.

## The layers, in order

1. Money. Who funds Congress. (The whole job today.)
2. Behavior in session: votes, bills, priorities. What they do with
   the power the money helps buy. This comes second, before
   everything else, because the point of following the money is
   seeing what it gets.
3. Election outcomes.
4. Perception: polling and ads.
5. Promises vs. reality.
6. The voter guide that brings it together.

A layer is finished before the next one starts. Do the current work
really well before doing more.

## Principles

- FEC filings are the source of truth. Every figure traces to a
  filing. If two sources disagree, the filing wins and the
  disagreement is written down.
- The input is the FEC bulk files, pinned to a versioned snapshot
  for each release: a fixed input is the only kind that can be
  verified exhaustively. The API never feeds the dataset. It
  audits it: cross-checks, freshness questions, one-off lookups.
- Show the evidence, never just the number.
- Money is exact. Integer cents, never floats. The grain is the
  two-year cycle; a career figure is the sum of its cycles.
- Money types are never blended. Individual, corporate PAC, AIPAC
  direct and UDP benefit are separate columns with separate names,
  because they are separate things.
- A flag is a money fact, not an insult: a member is flagged if they
  took AIPAC direct money or a UDP benefit. Corporate PAC money is
  judged by tiers with stated thresholds. Below a threshold is
  "below threshold", never "clean".
- Cutoffs differ by data family and are labelled wherever a figure
  appears. The current cycle is partial, and the site says so.

## How v2 gets built

- From scratch, in this repo, one small step at a time. One change
  per commit. A pull request small enough to review in minutes; if
  it grows, it gets split.
- The site exists from the start. It renders whatever the code can
  honestly show today and grows as modules land, so the app can be
  watched evolving. A section with no data yet says so; nothing is
  ever mocked or filled in.
- While v2 is built, v1 is the reference. Same pinned FEC snapshot
  in, and v2's output is compared against v1's. A difference is a
  question, answered by going back to the filings: sometimes v1 is
  right, sometimes v2 is. A difference is never tuned away to make
  a check pass.
- Layer 1 is done when the diff against v1 is zero unexplained
  differences and the code is small enough to read in one sitting.
  Only then does the site move to v2, and only then does layer 2
  start.

## When we reassess

The site is a walking skeleton: hand-written pages, no build
step, data as JSON files the pages fetch. That holds until a
named wall, not until it feels old. The walls, in the order
they arrive:

- **A second cycle.** 2028 candidates file during 2027, and
  the exporters and pages assume one cycle throughout. A
  second cycle forces cycle-scoped data and a way to move
  between cycles.
- **Layer 2's volume.** Roll-call votes run to roughly half a
  million positions per Congress. No fetch-and-render table
  survives that; layer 2's site side chooses pre-rendered
  pages or an API before it is built.
- **Pages per thing.** A voter guide means a page per person
  and per race. Hand-written pages cannot produce thousands;
  that wall ends the no-build-step principle.
- **Per-visitor or live features.** Ballot lookup, saved
  candidates, alerts, election-night updates. Each needs a
  server or a service; the export-and-commit pipeline is the
  wrong shape for live data.

The data layer does not fall at any of these walls: pins,
translation, and the key map are what the next presentation
layer gets built on. The principles tied to the site (no
build step, static JSON, GitHub Pages) are reassessed when
their wall arrives, not before.

**Decided Dec 4, 2026:** the third wall is the one we answer
now, ahead of its arrival, because interactive visualizations
are part of the destination. The site migrates to Astro with
React islands on Cloudflare Pages; the plan is MIGRATION.md.
The no-build-step principle is retired by that decision, on
this wall, as this section provides. Cutover completed the
same day: receipts-v2.pages.dev is the site, and the vanilla
pages it replaced are retired.

## Out of scope for now

New layers, user accounts, a social bot, paid hosting, state and
local races. All of those wait until layer 1 is done, and done well.
