# RRL: a rules language for the verdict

The design for a small domain-specific language — RRL, the
Receipts Rules Language — in which the verdict's factors and
blend are written once, as `.rrl` files, and compiled into
everything that currently has to be kept in agreement by hand:
the dbt models, their tests, the published-table registration,
the D1 schema, the API views, the site's verdict spec, and the
method-page text. Design decided by Craig on Dec 21, 2026, in
chat (the "Create a DSL for receipts" session, 19 decisions,
recorded at the end of this note). **Not yet built.** This note
is the spec; VERDICT.md remains the spec for what the verdict
computes — RRL is the spec for the language those computations
will be *written in*.

## Why

The verdict's rules today live scattered: formulas in
VERDICT.md, SQL in the rules layer, registration in the publish
list, schema in `pipeline/d1/schema.sql`, views in
`site/functions/api/views.json`, the ask-samples map, and
method-page prose written separately from all of it. Every rule
change is a multi-file edit, and the failure mode is known:
adding a table to the published set silently enrolls it in D1,
and the bookkeeping that enrollment requires (schema, views,
ask samples) has been missed before and caught by tests after
the fact (PRs #146/#147). RRL makes one declarative file per
factor the source of truth and generates the rest, so the
copies cannot drift — and so the rules themselves, with their
reasons attached, are what a reader of the method page sees.

The language is deliberately **not Turing complete**. It has
no loops, no recursion, and no user-defined functions. That
limitation is the point: every rule terminates, every rule can
be read top to bottom with nothing hidden in a function
somewhere else, and the closed set of constructs is what makes
full generation — and the guarantees below — tractable.

## Shape at a glance

```
rules/rrl/
  funding.rrl     # publish factor: the funding score
  votes.rrl       # publish + evaluate: the votes factor
  promises.rrl    # not_scored declaration
  conduct.rrl     # not_scored declaration
  verdict.rrl     # evaluate: roster, visitor inputs, blend, stamps
tests/rrl/        # bulk fixtures, referenced by name from the rules
```

Two block kinds:

- `publish factor` — a per-member fact computed in the
  pipeline. Compiles to the pipeline artifacts.
- `evaluate verdict` — a per-visitor computation (the blend).
  Compiles to a small JSON spec the site reads. dbt never sees
  it; the pipeline never runs it.

## The funding factor, fully written

This is the pilot rule. Its substance was locked in the
funding-factor session on Dec 21, 2026 (window-matched totals;
money raised from the campaign summaries; the two zero edges)
and its hand-built implementation is the PR #306 stack
(`window_totals` in the rules layer, with the published
funding table and D1 enrollment as the follow-on PRs in that
thread).

```
version 1
applies_to congress >= 119

publish factor funding {
  for each member, mark in [current, career]
  keyed by congress, candidate_id, mark_kind

  # Dirty money and money raised cover the same window,
  # always: the window is the mark's, and both sides take it.
  dirty_money : cents =
      marks.corporate_pac_kept
    + marks.aipac_kept
    + marks.udp_for

  money_raised : cents = total of campaign_summaries
    over the mark's window
    counting individual, committee, party
    excluding own_money, loans, transfers

  dirty_share : share = dirty_money / money_raised
  score : score = 100 * (1 - cap(dirty_share, 0, 1))
  precision score = 0.1

  when mark is no_money
    => absent
  when dirty_money > 0 and money_raised == 0
    => score 0, reason udp_only
  when dirty_money == 0 and money_raised == 0
    => null, reason no_countable_money

  explain """
    Funding score: 100 minus the share of the money raised in
    this window that came from corporate PACs, AIPAC, or UDP
    spending for them ({dirty_share} of {money_raised}).
    """

  example udp_only {
    given corporate_pac_kept = 0, aipac_kept = 0,
          udp_for = 500_00, money_raised = 0
    expect score = 0, reason udp_only
  }
  example no_countable_money {
    given corporate_pac_kept = 0, aipac_kept = 0,
          udp_for = 0, money_raised = 0
    expect null, reason no_countable_money
  }
}
```

Notes the example makes visible:

- UDP is in dirty_money and never in money_raised, so a
  dirty share can exceed 100% even with matched windows; the
  cap at 1 (funding floor of 0) applies generally, not only in
  the UDP-only edge.
- `no_money` produces **no row** (`absent`); the 0÷0 case
  produces a row with a null score and a stated reason. Those
  are different claims, and the language keeps them different
  (see "Three states").
- Money literals are written in cents (`500_00` is $500.00).
  Money is integer cents everywhere; there is no float money
  in the language.

## The votes factor (fragment)

Votes is fully defined in RRL in v1 — not consumed as an
opaque input. Its substance was locked on Dec 9, 2026
(VERDICT.md and the Learn spec): procedural votes score
inside the votes factor, tiered, gated, and capped. What is
new here is only the notation.

```
map tier_weight : weight {
  passage           => 1.0
    why: "passage is the unit; everything else is measured
          against it"
  terminal_cloture  => 0.5
    why: "half a passage — it can kill or save the bill,
          but it is not one"
  table_amendment   => 0.35
    why: "decides an amendment, not the bill"
  rule_question     => 0.25
    why: "decides the terms of debate, one step further
          from the bill itself"
  proceed_cloture   => 0.15
    why: "the furthest gate from the bill; it only decides
          whether debate begins"
  _                 => 0
    why: "everything else — quorum, adjournment,
          nominations, superseded votes — is evidence only"
}

cap procedural_share <= 0.25 of votes
  why: "procedural votes inform the factor; they never
        dominate it"

limit procedural_stamp_effect <= 1 level
  why: "procedural votes alone never move a verdict more
        than one stamp; the stamp says why when they move
        it at all"
```

A procedural vote scores only when all of its context gates
pass: it was a terminal gate (the measure died or advanced
there), no later passage vote by the member on the same
measure supersedes it, and the measure's text did not
materially change after it. The gates are written as `when`
conditions in `votes.rrl`; the fragment above shows only the
table and the caps.

The per-visitor half of the votes factor — the visitor's own
ratings, weighted by the five issue dials (Health; Guns;
Immigration; Taxes & the economy; Democracy & government,
mapped from CRS policy areas as in VERDICT.md) — is an
`evaluate` section in `votes.rrl`, consuming the declared
visitor inputs in `verdict.rrl` below.

## The verdict (fragment)

```
evaluate verdict {
  roster = [funding, votes, promises, conduct]

  input ratings : map bill -> rating
    retention = local_only
  input money : dial {
    stops = [not_at_all: 0, a_little: 15, a_lot: 35,
             decisive: 55]          # weight
    default = a_lot
    retention = local_only
  }
  input issues : dial per cluster {
    stops = 0..4
    default = 2
    retention = local_only
  }

  blend : score = weighted(funding, votes,
                           weights: [dial(money),
                                     remainder])
  when funding is null   => renormalize
  when funding is absent => renormalize

  stamp blend > 85        => "EARNED IT"
  stamp 50 <= blend <= 85 => "ON NOTICE"
  stamp blend < 50        => "NOT FOR YOU"
}
```

The dial stops are the published ones (Not at all / A little
/ A lot / It's decisive = 0% / 15% / 35% / 55% funding weight,
votes take the remainder; shipped default A lot, issue dials
at the middle). Promises and conduct appear in the roster as
`not_scored` factors (see Completeness), so the verdict
accounts for them as evidence lines, exactly as VERDICT.md
specifies.

## Grammar sketch

The whole vocabulary. Anything not on this list does not
exist in v1; adding to it is a language change (see
Non-goals).

- **Blocks:** `publish factor`, `evaluate`, `map`, `example`,
  and declarations (`version`, `applies_to`, `input`,
  `roster`, `status`).
- **Formulas:** arithmetic (`+ - * /`), comparisons, boolean
  `and / or / not`, and `when` clauses. Per member or per
  vote; no iteration constructs.
- **Aggregates:** `sum`, `count`, `weighted_mean` — each over
  a declared set and window, one pass over a named set. A
  window total is written as a block, not a call:
  `total of <model>` / `over the mark's window` /
  `counting <field>, ...` / `excluding <field>, ...` — an
  aggregate over a mark's window with named parts and
  exclusions.
- **Functions (closed list):** `cap`, `weighted`,
  `renormalize`, `dial`. That is all.
- **Maps:** literal lookup tables. The `_` default is
  mandatory; a map without one does not compile, so an
  unclassified input (a new `roll_call_kind`, say) can never
  silently fall through.
- **Literals:** money in integer cents (`500_00`), scores and
  shares as decimals, reason codes as bare names.

## Types

Every field and intermediate has a unit: `cents`, `share`,
`score`, `count`, `weight`. The compiler rejects mixed
units before any SQL exists:

- `cents + score` does not compile. `score / cents` does not
  compile.
- Division is the only way to produce a `share`, and only
  `cents / cents` (or `count / count`) produces one.
- A `score` is produced only by an explicit conversion from
  a `share` (the `100 * (1 - share)` shape) or by a weighted
  blend of scores.
- A `share` can never be published as money; a `cents` value
  can never be published as a score.

This is VISION.md's "exact cents, never blend columns" rule
as a compile error instead of a review catch.

## Three states

Every factor result is one of three states, and they are
distinct types in the language, not conventions:

- a **value** (73.4),
- **null with a reason** — a row exists; the factor was
  computed and the answer is "cannot be computed, here's
  why" (`reason: no_countable_money`),
- **absent** — no row; the factor does not apply to this
  member at all (`no_money`).

Any block that consumes a factor — the blend, a stamp rule,
an explain — must state what it does with each of the three
states, or it does not compile. This is the same discipline
as the mandatory map default: no silent fall-through,
anywhere.

## Rounding

Intermediates are exact: cents stay integers, shares stay
full-precision. Rounding happens exactly once, at publish,
half-up, scores to one decimal place. Stamps and downstream
blends consume the **published** (rounded) score.

The alternative — stamps on the exact score — was considered
and rejected for a concrete reason: 84.96 and 85.04 both
display as 85.0, but exact-score stamps would make one ON
NOTICE and the other EARNED IT. Two identical published
scores with different stamps is an unexplainable receipt.
What you see is literally what was scored.

## Sealed inputs

A `publish` block may only read fields that exist in a
registry generated from the dbt manifest — models, columns,
and their types, which is also where each field's unit is
attached. Consequences:

- An unknown or renamed field is a compile error at PR time,
  naming the field, not a dbt failure later.
- Raw staging models and raw FEC files are not in the
  registry for publish blocks, so a factor physically cannot
  read un-cleaned data. The layering is a compile rule, not
  a convention.
- The registry regenerates from the manifest, so upstream
  additions flow in automatically; upstream removals break
  the rule PR that still uses them, loudly.

## Visitor inputs and retention

Visitor inputs are declared in `verdict.rrl` like any other
input — typed, with stops and defaults (see the verdict
fragment). Every visitor input must declare `retention`,
and in v1 the only legal value is `local_only`. The
generated site spec carries the declaration, so "the profile
never leaves the browser" (VERDICT.md: the profile persists
in the visitor's browser; there are no accounts) is a
compiled property of the spec. An input that tried to
declare server retention would not compile until the
language itself is amended.

## Completeness

`verdict.rrl` holds the canonical roster of factors. Every
factor on the roster is either scored or declared
`status = not_scored` with its own explain:

```
factor promises {
  status = not_scored
  explain """
    Promises are tracked as evidence and are not part of
    the score yet.
    """
}
```

A roster entry with no file, or a factor file not on the
roster, fails the compile. A factor can never silently
vanish from the verdict; it can only be removed
deliberately, with the removal visible in the rule diff.

## Explain and why

- **Explain is required.** Every factor and the verdict
  block carries an `explain` block; no explain, no compile.
  Placeholders are typed: `{money_raised}` renders as money,
  `{dirty_share}` as a percent — the published explanation
  cannot state a number in the wrong unit. The compiler
  generates the method-page text and the verdict-reason
  strings from these blocks, so the published methodology
  is generated from the rules, not summarized from them.
- **Why is required** on every judgment constant: map
  entries, caps, limits, dial stops, stamp thresholds. The
  whys feed the method page, so the published reasons are
  the rules' reasons. Pure arithmetic (the 100 in
  `100 * (1 - share)`) is exempt — it is math, not judgment.

## What one compile produces

For the v1 scope, one compile of `rules/rrl/` produces all
of the following:

1. The dbt model(s) in the rules layer, per publish factor.
2. The dbt tests — every `when` clause and every `example`
   becomes a test.
3. The published-table registration for each new factor
   table.
4. The table's entry in `pipeline/d1/schema.sql`.
5. The table's entry in `site/functions/api/views.json`.
6. The table's entry in the ask-samples map.
7. The verdict spec JSON the site reads (dial stops and
   defaults, blend, renormalization, stamps, retention
   declarations).
8. The method-page text and verdict-reason strings, from
   the `explain` and `why` annotations.

## Guardrails

- **Generated files are checked in**, header-marked
  "generated from rules/rrl — do not edit". They are
  reviewed as diffs in PRs, like any other change.
- **CI regenerates and fails on any diff.** If the committed
  output does not match what the compiler produces from the
  `.rrl` sources, the build is red.
- **The compiler is deterministic** — no timestamps, no
  unordered output — so a diff only ever means a rule
  changed.
- **The compiler runs at PR time only.** The nightly runs
  the checked-in generated models exactly as it runs any
  other model. A bad rule fails a PR; it can never fail a
  nightly.
- **Errors are written for a human**, in plain English, with
  the file, the line, and a fix hint:

  ```
  funding.rrl:14 — can't add score to cents
    score = funding.score + corporate_pac_kept
                          ^^^^^^^^^^^^^^^^^^^^ is cents
    Fix: convert money to a share first (cents / cents),
    or drop it from the score.
  ```

## Versioning

Rule files are versioned and frozen by Congress. Each file
carries a `version` and an `applies_to`; published rows
carry `rules_version`. A rule change creates a new version
effective from a named Congress; old Congresses keep the
scores the old rules produced, and the method page shows
which version scored what. This mirrors the input side's
doctrine (bulk files pinned per release; updating a pin is
a deliberate commit, never automatic). Restating all history
under the newest rules was considered and rejected: a score
someone cited must not silently change.

## Examples and fixtures

- **Inline `example` blocks** live in the `.rrl` file, under
  the rule they test, for edge cases — the cases that carry
  judgment (funding's UDP-only, 0÷0, and `no_money` edges
  above). Anyone reading the rule sees its edges without
  opening another file.
- **Bulk fixtures** live in external files under
  `tests/rrl/`, referenced by name from the rule — volume
  data, like a synthetic member with dozens of roll calls
  across every tier, that would make a rule file unreadable.
- The compiler generates tests from both.

## Escape hatch (pilot only)

During the pilot only, a block may drop to raw SQL:

```
raw_sql "..." reason: "window function the language
                       cannot express yet"
```

Rules for the hatch: the reason is mandatory; the block is
fenced — no type guarantees inside it, and its `explain` is
still required and written by hand; CI lists every live
escape hatch in the PR summary, so the debt is always
counted. The hatch is **removed** when `.rrl` becomes
authoritative: anything still using it migrates into the
language or drops. After the pilot there is no hatch; a
rule the language cannot express is a language change — a
compiler PR plus a spec amendment to this note.

## Pilot and golden acceptance

RRL does not become the source of truth by declaration. It
earns it:

- **Funding** has a hand-built implementation (the PR #306
  stack). The pilot passes when the compiler, fed
  `funding.rrl`, reproduces the hand-built outputs
  output-for-output. Until then the hand-built models are
  authoritative and the generated ones are a diff to
  explain.
- **Votes** has no hand-built score to diff against. Its
  acceptance is hand-worked fixtures: small synthetic
  members with known votes, the expected score computed by
  hand and recorded in the fixture, reproduced exactly by
  the compiler.
- Only after both pass — and the escape-hatch count is
  zero — does `.rrl` become authoritative and the hatch
  come out.

## Build order

Each step is its own PR; Craig merges.

1. **This spec** — docs only.
2. **Parser + validator** for the funding subset, with the
   golden fixtures. No generation yet.
3. **Generators: pipeline** — dbt models and tests,
   published registration, D1 schema, views, ask samples.
4. **Generators: site** — verdict spec JSON, method-page
   and reason text.
5. **Funding pilot** — `funding.rrl` written; golden diff
   against the hand-built stack.
6. **Votes pilot** — `votes.rrl` and `verdict.rrl` written;
   fixture acceptance.
7. **Cutover** — hatch count verified zero, hatch removed,
   `.rrl` authoritative.

## Assumption

The compiler is written in Python, matching the pipeline
and its pytest suite, and lives with the pipeline tooling.
This was Muse's default in the design session, flagged
rather than separately decided; it is easy to change before
step 2.

## Non-goals

- **No money or marks definitions in v1.** The marks, the
  money windows, and the career-money definition stay where
  they are; RRL consumes them as sealed inputs. They are
  the v2 migration, after the pilot proves the compiler.
- **No Turing completeness**, ever, by design (see Why).
- **No compiler in the nightly.** Generation is a PR-time
  act; production runs checked-in artifacts.
- **No server-side profiles.** Visitor inputs are
  `local_only`; accounts and profile sync stay out, as in
  VERDICT.md.
- **No new verdict substance.** Every formula, tier, cap,
  and threshold in the examples above was decided in
  VERDICT.md, the Learn spec, or the funding-factor
  session. RRL changes where rules live, not what they say.

## Decisions recorded (Craig, Dec 21, 2026)

- Scope: verdict + funding + votes, all fully defined in
  `.rrl`; money/marks deferred to v2.
- Syntax: custom `.rrl` with a dedicated parser (over YAML
  config and over a Python-embedded DSL).
- Generation: full, all artifacts, with the guardrails
  above (chosen over a staged validate-first rollout after
  the full artifact surface for this scope proved small and
  already known).
- Boundary: both layers — publish factors to the pipeline,
  the evaluate block to a site spec.
- Types: strict, units enforced by the compiler.
- Explain: required; no explain, no compile.
- Escape hatch: pilot only, removed at cutover.
- Votes: full definition in `.rrl`, including procedural
  tiers and caps; acceptance by hand-worked fixtures.
- Vocabulary: standard — formulas, aggregates, maps; no
  user-defined functions.
- Versioning: frozen by Congress; published rows carry
  `rules_version`.
- Rounding: exact intermediates, round once at publish,
  stamps on the published score.
- Compiler placement: PR-time only.
- Three states: formal — value, null-with-reason, absent;
  consumers handle all three or do not compile.
- Inputs: sealed, registry generated from the dbt manifest.
- Examples: inline for edges, external fixtures for bulk.
- Visitor inputs: declared and typed, `retention:
  local_only` mandatory and the only legal v1 value.
- Completeness: every factor scored or explicitly
  `not_scored`; no silent omissions.
- Why: required on every judgment constant, feeding the
  method page.
- Layout: one file per factor under `rules/rrl/`, plus
  `verdict.rrl` holding the roster.

## Amendment (Craig, Dec 22, 2026)

Readability pass on the funding rule, before the pilot:

- The `window_total(...)` call is replaced by the block form
  — `total of <model>` / `over the mark's window` /
  `counting ...` / `excluding ...` (Style A, chosen over a
  labeled-list form and an inline form). The old call is a
  parse error pointing at the block; one spelling only.
- The funding values are renamed for what they are:
  `numerator` → `dirty_money`, `denominator` →
  `money_raised`, in the formula, the `when` clauses, the
  explain placeholders, and the examples.

Nothing else changes: the aggregate is the same, the types,
three states, and guardrails are untouched, and the
generated SQL is identical apart from the names.

## Votes pilot: what is settled, what is blocked (Dec 22, 2026)

Step 6 was attempted on Dec 22, 2026 and stopped where the
locked docs stop. The tier map, cap and limit already in
`rules/rrl/votes.rrl` are the whole of the votes factor that
the docs fully define. The publish block cannot be written
yet — not because the work is large, but because five
decisions the docs never made are load-bearing, and writing
the block anyway would invent them. They are recorded here
for Craig, with the part that *is* settled first.

### Settled: the data kinds land on the tiers

`roll_call_kinds` names every roll call; the tier table
(READ_THE_FLOOR.md, Procedural Record) weights five tiers.
The landing of each data kind on a tier is fully derivable
from those two places and is recorded here so the fixture
work starts from it:

| roll_call_kind | tier in votes.rrl | weight |
|---|---|---|
| passage, concur, conference_report, veto_override, amendment (the swipe kinds) | passage | 1.0 |
| cloture_passage | terminal_cloture | 0.5 |
| table_bill | terminal_cloture | 0.5 |
| table_amendment | table_amendment | 0.35 |
| recommit | table_amendment | 0.35 |
| rule | rule_question | 0.25 |
| previous_question | rule_question | 0.25 |
| cloture_proceed | proceed_cloture | 0.15 |
| other | _ | 0 |

Two landings worth seeing: `table_bill` shares the
`terminal_cloture` tier (the tier is "a terminal gate at
0.5"; its key is named for cloture), and `recommit` shares
the `table_amendment` tier at 0.35. The map's keys are tier
names, not data kinds.

### Blocked: five decisions for Craig

1. **Direction.** How a yea or a nay on each procedural
   kind reads as for or against the measure. The docs give
   tiers and gates and never say: a yea to table is against
   the bill, a yea on cloture is for advancing it — that
   table exists nowhere. Without it, no procedural vote
   can be matched against a visitor's rating, and no
   fixture score can be computed by hand.
2. **Component math.** How the procedural component
   becomes a number (a match percent over the rated
   measures where the member holds a scored procedural
   vote? tier-weighted?), and how the passage and
   procedural lines combine into the one votes score the
   blend consumes, under the 25% cap — a cap on the
   procedural share of the factor's total weight,
   renormalized, or a fixed split when both lines exist?
   VERDICT.md states the two lines and the cap bound, not
   the combination. The stamp limit
   (`limit procedural_stamp_effect <= 1 level`, recorded
   in votes.rrl) is enforced nowhere either: its
   enforcement point is the verdict's stamp step, on the
   evaluate side.
3. **Published shape.** The votes factor is
   visitor-relative — it is computed against a visitor's
   ratings — so there is no per-member score for the
   pipeline to publish, and the compiler's one publish
   shape is keys + score + reason (member_funding's
   shape). Candidates: publish the gated procedural
   record per member × roll call (kind, tier, gates
   passed — the expansion READ_THE_FLOOR.md requires of
   every scored procedural vote) as the factor's table,
   with all scoring in the evaluate half; or publish per
   member × bill effective positions; or another shape.
   The first needs a second publish shape in the compiler.
4. **The terminal gate, precisely.** The prose ("died or
   advanced there"; "no later passage vote on the same
   measure supersedes it"; "no later vote by the member
   on the same measure contradicts the reading") permits
   more than one test: the member's own later passage
   vote, or any later passage roll call on the measure?
   Is the vote's own outcome — a table that succeeded, a
   cloture that failed — terminal by itself, regardless
   of what came later? In the member's chamber only? Gate
   (b)'s "contradicts the reading" also waits on
   decision 1.
5. **The text-changed gate has no data.** No model flags
   a substitute replacing a measure's text after a vote:
   amendments carry author and purpose, no substitute
   flag, and bill text versions are not joined to roll
   calls for this. The gate cannot be computed from
   today's data. It needs a data build, or a v1 ruling
   that the gate is deferred, with the limit stated
   wherever the score shows.

### Compiler mechanics that follow the decisions

Not decisions, but work that only has a shape once 1–3
are answered: the sealed registry carries only the funding
inputs (a votes field is a compile error today —
"unknown field member_votes.position"), and the unit
system has no home for a position or a kind. The
generator expresses single-model scalar rules plus the
total block: `weighted_mean` validates (it is on the
closed function list) but does not generate ("the step-3
generator cannot express weighted_mean() yet"), and maps
do not generate SQL. The rules project has no
member-positions model — positions are pipeline models
keyed by bioguide_id, and factor tables key by
candidate_id.

### Fixtures

None were written. Every hand-worked fixture's expected
score needs decisions 1 and 2; a fixture written today
would record invented semantics as if they were locked.
The tier landing table above is the part of the votes
acceptance the docs do settle.
