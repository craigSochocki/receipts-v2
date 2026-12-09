# Read the Floor: Feature Spec

Spec, December 9, 2026. Craig approved the ladder shape and
asked for the same learning experience for elections and for
funding, so this specifies a shared **Learn** system with Read
the Floor as its first track (see "One ladder, three tracks"
below). All open questions were worked through and decided the
same day; see "Open questions" and "Acceptance." Nothing in
this spec is built yet; each build step is its own PR and its
own approval.
`VISION.md`, `SPEC.md`, and `BILLS_MODEL.md` stay in force and win
any disagreement with this spec.

## The problem

A member of Congress can shape an outcome without ever casting a
readable vote on it:

- Vote for a rule that blocks every amendment, then say they
  wanted a better bill.
- Vote against ending debate, then say they never voted against
  the bill itself.
- Rely on leadership never scheduling a bill, so there is no vote
  to explain at all.
- Let a bill die by objection or delay, where no roll call exists.

Floor proceedings are public, but the procedure is the hiding
place. Most Americans cannot tell a kill vote from a passage vote,
because both look the same on screen: people talking, then a tally.

Craig's words for the mission this serves, from the Dec 5 scoping:
shine light into what is happening in our government, and help
people retake power and control over our governance.

## What this feature is

**Read the Floor** teaches a visitor to decode floor proceedings,
then applies that decoding to the real record in receipts-v2.

It has two halves, in that order:

1. **Learn it** — a progressive explanation of how the floor
   works, from the most basic idea to the expert moves, in plain
   English, one new idea per level.
2. **See it on the record** — the same ideas applied to actual
   bills, roll calls, and members, every claim tapping through to
   the official record behind it.

Learning without the record is a civics lesson. The record without
learning is the current problem. This feature is the join.

## Audience

- First visitor: a casual voter on a phone, no prior knowledge of
  Congress assumed (same first visitor as `SPEC.md`).
- The visitor's goal, in their words: "I want to watch floor
  proceedings and understand what is happening."
- Secondary: a returning visitor checking one bill or one member
  who wants the procedural story, not the lesson.

## Hard lines

These extend the hard lines in `SPEC.md` to procedure.

1. **Official record is ground truth.** House Clerk and Senate
   roll-call records, GovInfo (Bill Status, Congressional Record),
   and the published House and Senate floor schedules are the
   sources. News coverage and other trackers are cross-checks only.
2. **Decode the motion, never invent the motive.** The feature
   states what a motion *does* ("a yes vote tables the amendment,
   ending it without a vote on its merits"). It does not state why
   a member voted that way unless the member's own statement is
   shown, dashed, as a statement — the `SPEC.md` rule for the
   three kinds of truth.
3. **Procedural votes are never blended into passage votes.**
   A vote on a rule, on cloture, on tabling, on the previous
   question, or on recommitting is shown in its own labeled class.
   This matches the settled promises rule in `SPEC.md`: the
   settling vote is final passage in the member's own chamber;
   procedural votes are listed, never scored as passage.
   It also matches the data: `roll_calls.swipe_kind` is null for
   exactly these kinds today, and `BILLS_MODEL.md` step 3 publishes
   votes whole precisely so the procedural record exists.
4. **No record, no claim.** Much floor action leaves no roll call:
   unanimous-consent requests, most objections, voice votes,
   quorum calls used as pauses. Where the official record does not
   name who acted, the feature says so. "No receipt for this step"
   is a finding, shown as such — it is itself accountability
   information.
5. **Plain English first.** Every term (rule, cloture, table,
   recommit, suspension, conference report) is explained in one
   plain sentence the first time it appears on a screen, then
   defined fully in the glossary (see below). No term is used as
   its own explanation.
6. **Placeholder data is labeled.** Any worked example built on
   sample figures carries the visible PLACEHOLDER DATA tag from
   `SPEC.md`. Live screens show only real record data; a step
   with no data says so.

## The progressive explanation: the ladder

The core of the feature. Eight levels, toddler to expert, the
same shape as the ELI5 ladder Craig is learning from. Each level
adds exactly what the previous level lacked: a new actor, a new
mechanism, a number, a tradeoff. No level restates a lower level
in bigger words.

The through-line, true at every level: **power is split on
purpose, so an outcome requires different actors to agree — and
procedure is where that agreement is won, lost, or hidden.**

| Level | Name | The one new idea | What the visitor can now do |
| --- | --- | --- | --- |
| 1 | Toddler | A big group needs rules, and different people make, enforce, and interpret them | Say why there are three branches |
| 2 | Kindergartner | Like a classroom: one group writes the rules, one runs the day, one settles disputes. Nobody does all three | Spot which job is on screen |
| 3 | Primary school | The federal government does the jobs too big for one state. The Constitution is its written plan. A bill is a written idea for a law | Name the chamber, the bill, and the stage in one sentence |
| 4 | Middle school | Congress is two chambers with different designs: House, 435, 2-year terms, reacts fast; Senate, 100, 6-year terms, slows things down. A bill must pass both, word for word | Explain why the same bill is debated twice, differently |
| 5 | High school | Committees do most of the work before the floor. The floor is the formal, public part: controlled debate, amendments, motions, recorded votes. The President signs or vetoes; Congress can override with 2/3 of both chambers | Follow a bill's path and name where it currently sits |
| 6 | College | **The three reading questions** (below). Leaders control House floor time; the Senate runs on unanimous consent or 60 votes. Most floor speeches are for the record, not to persuade the room | Watch live proceedings and tell debate, delay, and decision apart |
| 7 | Graduate | The House rule for each bill (open, structured, closed), the previous question, tabling, recommittal; Senate cloture, the amendment tree, quorum calls as pauses, suspension bills (House, 2/3), conference reports | Identify the real kill vote in a sequence, and name who controlled whether it happened |
| 8 | Expert | Reconciliation (Senate, 51 votes, budget only), discharge petitions, veto-override sequencing, unanimous-consent agreements as invisible legislation, and the open specialist arguments: filibuster as design vs. accident, leadership centralization vs. committee power | Read a floor day the way a staffer does, and state what the record cannot show |

### The three reading questions (Level 6, the hinge)

Everything before Level 6 builds to these; everything after is
applying them. They appear on every live screen in this feature.

1. **What stage are we in?** Debate, amendments, a procedural
   vote, final passage — or a pause?
2. **Who controls what happens next?** In the House, the majority,
   through the rule set before debate began. In the Senate,
   everyone, through unanimous consent — or no one without 60.
3. **Is this vote the real decision?** Often it is the vote on the
   rule, on cloture, or on tabling that decides the outcome, while
   the later passage vote is a formality — or never happens.

### How the ladder is presented

- One screen, read top to bottom, levels in order, each led by
  its level name. Phone first, per `SPEC.md`.
- A level is locked to nothing: a visitor can stop at any level
  and use the feature. Deeper levels are offered, never required.
- Each level from 4 up ends with one real, annotated example from
  the record (a roll call in receipts-v2), so no idea stays
  abstract for more than one level.
- A visitor's place in the ladder is saved in browser storage,
  like bill ratings in `SPEC.md`. Accounts come later, as there.
- One compact visual carries the whole ladder: the three branches
  across the top, the bill-to-law path underneath, with the three
  reading questions pinned beside the floor step.

## One ladder, three tracks: the Learn system

Craig's call, December 9, 2026: the ladder is not a one-off for
floor procedure. It is the app's teaching pattern. A visitor who
only gets data does not get the deep understanding the app exists
to teach — why a record means what it means.

So the ladder becomes a shared **Learn** system: one format, the
same eight levels and rules (one new idea per level, plain English
first, a real annotated example from the record from Level 4 up,
stop at any level, place saved in browser storage), applied to
each domain the app covers. Tracks cross-link at the exact level
where they touch: the Floor track's Level 5 points at the Funding
track's lobbying level; the Elections track's primary level points
at the Floor track's Level 3.

### Track A: Read the Floor (specified in full above)

Through-line: power is split on purpose, and procedure is where
agreement is won, lost, or hidden.
Hinge (Level 6): the three reading questions.

### Track B: How Elections Work

Through-line, true at every level: **an election is a sequence of
filters — who can run, who can vote in each round, and who counts
— and each filter changes who wins before a single general-election
vote is cast.**

| Level | The one new idea |
| --- | --- |
| 1 Toddler | A group picks its helpers by voting |
| 2 Kindergartner | Picking a class helper: everyone suggests, the group narrows it down, then everyone chooses |
| 3 Primary school | There are two votes, not one: a primary picks each party's candidate, a general election picks the winner. A cycle is one full round, every two years |
| 4 Middle school | The map is the election: districts (House), states (Senate), terms and staggered classes, who is up when. Incumbent, challenger, open seat |
| 5 High school | The filters before the filters: ballot access, filing deadlines, eligibility, primary types (open, closed, top-two), runoffs, and certification — results are unofficial until a state certifies them |
| 6 College | **The reading questions for elections:** What round is this? Who was allowed to vote in it? Is this result certified, called, or inferred? Money, turnout, and incumbency as incentives that act differently in a primary than a general |
| 7 Graduate | The machinery receipts-v2 actually joins on: Election above Race, primaries sourced state by state (OpenElections, state offices; the FEC book as audit), generals from state counts, the matcher problem — a called race can lack a count, a name on a ballot is not a Person until it is matched |
| 8 Expert | Where specialists argue: primary electorates vs. general electorates and what that does to incentives in office, gerrymandering and its limits as an explanation, election-administration variation across 50 systems, and what a result can and cannot prove about what voters wanted |

Record surfaces this track teaches toward (all already in
`SPEC.md` / `SCOPING.md`): Results, Races, challenger comparison,
the verdict's "is this seat even contested" context.

### Track C: How the Money Works

Through-line, true at every level: **money types are different
things, they move through different legal channels with different
limits and different disclosure, and blending them is how the
record gets hidden.**

This track *is* Door 1's funding story, re-cut as a ladder. The
story's 11 steps stay as they are in `SPEC.md`; the ladder is the
same material at reading depth, for a visitor who wants to go
slower than a scroll. Whether the ladder replaces, precedes, or
sits beside the story steps is part of open question 1 below.

| Level | The one new idea |
| --- | --- |
| 1 Toddler | Running a group costs things, and people give to help |
| 2 Kindergartner | Like a bake sale for a candidate: small gifts from many classmates are a different thing from one rich uncle paying for everything |
| 3 Primary school | Candidates raise money and spend it, and they must report it to the FEC. A filing is the receipt; a cycle is the reporting period |
| 4 Middle school | The channels are separate: money to the candidate, money to a PAC, money spent *about* a candidate by outsiders. A contribution is not independent spending, and neither is the candidate's own money |
| 5 High school | Limits and disclosure differ by channel: individual limits, PAC caps ($5,000 per candidate per election for a multicandidate PAC), unlimited independent spending by super PACs, and dark money — spending whose original donor is not disclosed. Exact cents, never blended |
| 6 College | **The reading questions for money:** Whose money is this, originally? Which channel did it move through? Was it spent *for*, *against*, or *given to*? Benefit as receipts-v2 counts it: contributions plus spending for, plus spending against the opponent, credited per the settled benefit rule |
| 7 Graduate | The structures: earmarking and conduits (a PAC forwarding many individuals' gifts — AIPAC's $10k of its own money vs. the millions routed through it), joint fundraising, committee-to-committee transfers, bundlers, leadership PACs, and lobbying (LDA filings) as the separate record of what funders *wanted* |
| 8 Expert | The hiding places and the arguments: front groups (the SCOPING pattern — a constituency name, a few outside funders, a non-disclosing hop, funders invisible until after the election by the filing calendar), the 990 hop past FEC disclosure, coordination rules and their enforcement gaps, and what filings structurally cannot show |

Record surfaces this track teaches toward: the roster and its
marks, Donors, bloc sheets, the money ladder, evidence screens,
front-group detection.

### What the Learn system changes, and what it does not

- It does not add data. Every track teaches toward record
  surfaces that already exist or are already specced.
- It gives every future domain a teaching shape in advance:
  when promises, statements, or markets land, they get a track
  outline before they get screens.
- It sharpens open question 1: the choice is no longer where one
  ladder lives, but whether Learn is a place in the app.

## The record surfaces

The ladder teaches. These surfaces apply it. Each is a separate
build step and a separate approval; none ships on the strength of
this spec alone.

### 1. Bill page: the Floor Story

A strip on each bill's page, reading left to right:

Introduced → Committee → Rule / floor terms set → Floor debate
and amendments → Passage vote in this chamber → Other chamber →
Conference (if the texts differ) → President.

- Each step shows: what happened, when, and the receipt (roll
  call, rule, or schedule entry) behind it.
- Procedural steps are drawn in their own labeled style, distinct
  from passage steps — never the solid style `SPEC.md` reserves
  for a vote cast on the merits.
- A step that ended the bill is marked as the ending step, in
  plain words: "Ended here: the motion to table passed 218–211.
  The amendment was never voted on directly."
- Steps with no official record say "No receipt for this step"
  (Hard line 4).

Data this needs, and its state today: `bills` / `bill_details`,
`roll_calls`, and `amendments` (remodel steps 1–2, built Dec 9,
2026); `votes` published whole (remodel step 3, not yet built);
House floor schedule (built in the step-5 plan, per `SPEC.md`
Forecasts); Senate floor activity from the Senate Daily Press
Gallery floor log (named in `SPEC.md`, not yet a reader).

### 2. Roll-call decoder

Tapping any roll call — from a Floor Story, a member page, or the
Bills tab — opens its plain-English decoding:

- **The question, translated.** The filed question text ("On
  Motion to Table the Amendment") and, directly under it, one
  plain sentence: "A yes vote ends this amendment without voting
  on whether it is a good idea."
- **What a yes does / what a no does.** Two lines, always both.
- **Is this the real decision?** Yes, no, or "this sets up the
  real decision," with the one-line reason.
- **The tally and the member's position**, where the visitor came
  from a member page, linked to the filed roll call.

The translation is a published, versioned lookup keyed to the
question patterns already in `roll_call_kinds` — the same fixed
match order that derives `swipe_kind` — extended with a plain
sentence per kind. It is never generated per roll call at runtime
and never written by an AI (the `SPEC.md` rule for forecast
reasons applies here by analogy).

### 3. Member page: the Procedural Record

A separate section on the member's record, beside — never merged
into — the passage record:

- Counts by class, each expandable to its roll calls: votes on
  rules, votes on cloture, votes to table, votes on the previous
  question, votes to recommit.
- Each class carries its one-sentence plain explanation.
- **Scoring (DECIDED December 9, 2026, Craig): procedural votes
  ARE included in the verdict — carefully weighted, and only in
  context.** Not as passage votes, never blended invisibly, and
  never 1:1. The rules:

  **Separate component.** The verdict shows a Passage record and
  a Procedural record as distinct lines, each with its weight
  stated. A visitor can expand either to its roll calls. This
  amends the promises rule's "listed, never scored" for this
  class only, and only under the gates below; promises still
  settle on passage votes alone.

  **Terminal-gate gate.** A procedural vote is scored only when
  it was a real gate: the bill or amendment died or advanced
  there, and the member cast no later passage vote on the same
  measure that supersedes it. If a passage vote exists, the
  passage vote governs and the procedural vote is evidence only.

  **Context gates (all must pass before a vote scores).**
  (a) The kind is a decisive kind in the tier table below —
  quorum calls, adjournment, and nominations never score.
  (b) No later vote by the member on the same measure
  contradicts the reading (the supersede rule above).
  (c) The measure's text did not materially change after the
  procedural vote (a substitute replacing the text resets the
  record for that measure).
  (d) The context is displayed with the score: which gate it
  was (final cloture vs. motion-to-proceed cloture are different
  tiers), what happened next, and any public statement by the
  member about that vote, shown dashed as a statement.

  **Weight tiers (DECIDED December 9, 2026, Craig — approved
  as proposed).** Passage vote = 1.0, the unit. Terminal cloture
  on passage, or a successful motion to table the bill itself =
  0.5. Motion to table an amendment, or a motion to recommit =
  0.35. A vote on the rule for the bill, or on the previous
  question = 0.25. Cloture on the motion to proceed = 0.15.
  Everything not listed = 0, evidence only.

  **Caps (approved with the tiers).** The procedural component
  is capped at 25% of the total votes-factor weight in the
  verdict blend, and procedural votes alone cannot drop a stamp
  more than one level — the same one-level limit `SPEC.md`
  already applies to broken promises, with the stamp saying why
  when it happens.

  **Published or it does not ship.** The tiers, gates, and caps
  are published on the method page, versioned like every other
  scoring rule in `SPEC.md`, and every scored procedural vote
  expands to: its kind, its tier, which gates it passed, and the
  roll call behind it.

This surface waits on `BILLS_MODEL.md` step 3 (votes published
whole). Until then the underlying positions exist only in the raw
files, which is the hole step 3 exists to close.

### 4. Glossary

One page, linked from every first use of a term:

- One plain sentence, then one short paragraph, then one real
  example from the record, per term.
- Starting term list: bill, roll call, committee, markup, rule
  (open / structured / closed), presiding officer, whip (the job),
  amendment, substitute amendment, motion to table, previous
  question, motion to recommit, unanimous consent, quorum call,
  filibuster, cloture, suspension of the rules, conference report,
  reconciliation, discharge petition, veto, override.
- The glossary is the Methodology-page pattern from `SPEC.md`:
  jargon explained once, fully, in one findable place.

### 5. Watch-along (later, not in the first build)

**Ownership (DECIDED December 9, 2026, Craig): one page, in
Learn, fed by Forecasts data.** The page is the Floor track's
capstone and lives in the Learn hub; its schedule data is the
Forecasts feature's export — no second schedule reader is built
for Learn. Each item links out to its Forecasts entry for the
prediction layer.

A page for a day Congress is in session: the published floor
schedule, decoded in advance with the three reading questions
applied to each scheduled item — what stage, who controls it,
which vote is the real decision. Post-hoc at first (decoded after
the roll calls publish); live sync with video is a non-goal
below.

## Data and sources

Each new source follows the v2 pattern from `SPEC.md`: a pinned
source with a SOURCE.md note, a reader, and an exporter. Joins use
existing keys only: bill (`bill_key`), roll call (chamber,
congress, session, roll number), amendment (`amendment_key`),
Person (Bioguide on the crosswalk). No join depends on a name.

| Data | Source | Feeds | State today |
| --- | --- | --- | --- |
| Roll calls, questions, tallies | House Clerk and Senate roll-call XML | Floor Story, decoder, Procedural Record | Built; `swipe_kind` derived in `roll_call_kinds` |
| Member positions, all roll calls | Same files, published whole | Procedural Record | Blocked on BILLS_MODEL step 3 |
| Amendments and purpose | Same files, via `amendments` | Floor Story, decoder | Built Dec 9, 2026 (remodel step 1) |
| Bill identity and details | Vote files; GovInfo BILLSTATUS | Floor Story steps | Built Dec 9, 2026 (remodel step 2) |
| Rules for bills (House) | House Rules Committee reports, via GovInfo / docs.house.gov | Floor Story, decoder, Level 7 | New. No reader exists. First gap to scope |
| Floor schedules | House "Bills This Week" file; Senate Daily Press Gallery floor log | Watch-along, Forecasts (existing) | House built (step-5 plan); Senate named, not built |
| Floor debate text | Congressional Record, via GovInfo | Worked examples, statements corpus (SCOPING family 3) | Named in SCOPING build order step 5; not built |
| Plain-English question translations | Curated, published lookup in the repo | Decoder, all surfaces | New editorial data. DECIDED Dec 9, 2026 (Craig): publish unreviewed, fix through the review queue after — see decided question 4. Dependency: the review queue's publish bug (review.json has never published; an empty queue should still publish as an empty list) must be fixed before this workflow can rely on it |

Freshness: floor data is per-family, per `SCOPING.md`. Roll calls
and schedules are daily batch in the nightly pipeline; nothing in
v1 of this feature is real-time.

## Build order (proposal, each step its own PR)

1. **The ladder, static.** The eight-level explainer plus the
   glossary, as the Learn hub's Floor track. No new data. This is
   the smallest shippable piece and the one Craig can judge first.
   (Built as the Learn skeleton: hub, Floor track, glossary, and
   the other two tracks as labeled outlines. The course pass
   followed the same day, from a product interview with Craig:
   depth grows with the ladder, try-its sit only where a check
   tests the level's idea and are built on the real record, the
   page remembers the furthest level reached, and Level 8 ends
   with doors out to the record.)
   Shape per the decided question 2: Levels 1–5 are shared and
   chamber-neutral, Level 6 forks ("Which floor are you
   watching?"), Levels 6–7 are per-chamber paths, Level 8 rejoins.
   Build order inside that shape: the House path is built first;
   the Senate path's slot ships present and labeled as the next
   build, never as a separate ladder stitched in later.
2. **The roll-call decoder.** The curated translation lookup,
   applied to roll calls already published. Ships on existing
   screen files.
3. **The Floor Story on bill pages.** Needs the House rules
   source scoped and read; Senate steps ship with the data that
   exists and say so where it does not.
4. **The Procedural Record on member pages.** After BILLS_MODEL
   step 3 lands.
5. **Watch-along.** After the Senate floor-log reader exists;
   shared work with the Forecasts feature in `SPEC.md`.

Each step follows the repo rules: one change per commit, docs move
with the code, nothing merges or goes public without Craig's
go-ahead.

## Non-goals

- No live video, no syncing explanations to a C-SPAN stream, no
  play-by-play. The record is the product; video is the visitor's.
- No real-time alerts in v1.
- No motive attribution, no "why they really voted" copy (Hard
  line 2).
- No procedural scoring outside the gates, tiers, and caps in
  the Procedural Record section (decided question 3).
- No state legislatures. Federal only, matching current scope.

## Open questions for Craig

One at a time when this spec is discussed; listed here so none
is decided silently inside a build.

1. **DECIDED December 9, 2026 (Craig): Learn is a hub and a
   third front door.** The home page gains Door 3 — Learn,
   "Understand how it works" — beside Door 1 (funding story) and
   Door 2 (verdict). This amends `SPEC.md`'s "There is no third
   door" and its site map; that amendment is recorded here and
   lands in `SPEC.md` when this spec is approved as a whole, not
   silently inside a build. Tracks also cross-link from the
   record surfaces they teach (a cloture vote links to the Floor
   track, a primary result to the Elections track), but the hub
   is their home.
1b. **DECIDED December 9, 2026 (Craig): track order is Floor,
   then Elections, then Money.** Floor ships first as the only
   fully specced track; Elections second, teaching toward record
   surfaces that already exist; Money third, re-cutting Door 1's
   funding story at reading depth.
2. **DECIDED December 9, 2026 (Craig): design C, build House
   first inside it.** Shared Levels 1–5, a fork at Level 6
   ("Which floor are you watching?"), per-chamber Levels 6–7,
   rejoin at Level 8. The House path is built first; the Senate
   path ships as a labeled slot in the same structure. Reason
   recorded: the chambers never share a level, so a visitor is
   never taught a House model as if it were the Senate's, and
   nothing already shipped has to be reopened when the Senate
   path lands.
3. **DECIDED December 9, 2026 (Craig): procedural votes are
   included, carefully weighted, in context — tiers and caps
   approved as proposed.** The full rule — separate component,
   terminal-gate gate, context gates, tiers (0.5 / 0.35 / 0.25 /
   0.15 against passage at 1.0), and the 25% cap with the
   one-level stamp limit — is in the Procedural Record section.
4. **DECIDED December 9, 2026 (Craig): publish unreviewed, fix
   through the review queue after.** Translations go live as
   drafted; a flag in the review queue is the correction path,
   and a corrected translation replaces the drafted one
   everywhere it was used, with the correction visible in the
   queue's record. No pre-publish review gate. Named dependency:
   the review queue currently does not publish at all
   (review.json 404s in every snapshot checked; the empty queue
   is legitimate but should publish as an empty list) — that bug
   must be fixed before the decoder ships on this workflow, or
   the correction path does not exist.
5. **DECIDED December 9, 2026 (Craig): Watch-along is one page
   in Learn, fed by Forecasts data** — the Floor track's
   capstone, powered by the Forecasts schedule export, linking
   out to each bill's forecast. See the Watch-along section.

## Acceptance for the spec itself

**All open questions are decided (December 9, 2026).** Craig has
reacted to and approved:

- the eight levels and the one new idea per level,
- the three reading questions as the hinge,
- the hard line that procedural votes are never scored *as*
  passage votes — they score separately, under the decided
  tiers, gates, and caps,
- Learn as a third door, track order Floor → Elections → Money,
- design C for the Floor track, House path built first,
- procedural votes included in the verdict (decided tiers),
- translations publish unreviewed, fixed via the review queue,
- Watch-along in Learn, fed by Forecasts data.

This spec was filed into receipts-v2 by PR at Craig's go-ahead,
with the `SPEC.md` amendments it records (the third door;
procedural scoring inside the votes factor) made in the same
change. Nothing is built on the strength of this spec alone;
build step 1 (the ladder, static) is its own approval.
