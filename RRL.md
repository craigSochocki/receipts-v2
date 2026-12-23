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
    why: "passage is the unit; everything else is measured against it"
  concur            => 1.0
    why: "agreeing to the other chamber's version is a final vote on the bill"
  conference_report => 1.0
    why: "adopting the agreed version is a final vote on the bill"
  veto_override     => 1.0
    why: "an override is a final vote on the bill"
  amendment         => 1.0
    why: "a rated amendment is its own card, matched the way a bill is"
  cloture_passage   => 0.5
    why: "half a passage — it can kill or save the bill, but it is not one"
  table_bill        => 0.5
    why: "a successful motion to table the bill itself kills it, without a vote on passage"
  table_amendment   => 0.35
    why: "decides an amendment, not the bill"
  recommit          => 0.35
    why: "sends the bill back to committee; it is not a vote on passage"
  rule              => 0.25
    why: "decides the terms of debate, one step further from the bill itself"
  previous_question => 0.25
    why: "ends debate on the rule, as far from the bill as the rule itself"
  cloture_proceed   => 0.15
    why: "the furthest gate from the bill; it only decides whether debate begins"
  _                 => 0
    why: "everything else — quorum, adjournment, nominations, superseded votes — is evidence only"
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

The map's names are the published `roll_calls.roll_call_kind`
values, so each roll call finds its weight by name (Dec 22,
2026; the fragment first used working names the table never
carried). The final votes the match score counts today, on a
bill or on a rated amendment, weigh 1.0; the procedural weights
are SPEC.md's.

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

## No escape hatch

During the pilot a block could drop to raw SQL with a stated
reason. No production rule ever did, and the hatch was removed
at cutover (Craig, Dec 23, 2026); `raw_sql` is now a compile
error. A rule the language cannot express is a language
change: a compiler PR plus a spec amendment to this note.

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

Both passed, and Craig gave the word on Dec 23, 2026. The
`.rrl` files are the source of truth for the verdict: change
the rule, regenerate, and never edit a generated file. The
hand computation of funding stays in the tests as an
independent check on the compiler. The method page's wording is
still written by hand; its cut-offs, money stops, cap and vote
weights come from the generated verdict spec.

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

## Amendment (Dec 22, 2026): the votes record

A votes score depends on the visitor's ratings, so the
pipeline has no score per member to publish. `votes.rrl`
gets a second publish shape instead:

- `publish record <name>` makes one row per member and vote:
  the keys, the named states it carries, and a weight. Its
  `when` clauses may only say `=> absent`, and its examples
  expect a weight or `absent`.
- A map can be looked up by a field that names a kind:
  `tier_weight(procedural.roll_call_kind)`. This is the
  map, not a user-defined function.
- Its inputs are the facts in `member_procedural_votes`.

How the docs' gates are read. Craig's decisions of Dec 22,
2026 are listed below. Three readings are still Claude's,
because no decision covers them: a yes on cloture is for the
bill, a yes on tabling the bill is against it, and a failed
motion to table never counts. Craig was told of the first two
and did not object.

- **Terminal**: the member's last procedural vote on the
  bill in their chamber, with no later final vote of their
  own. A member who missed the final vote keeps their last
  gate. A failed motion to table the bill never counts.
- **Direction**: yes on cloture, a rule or the previous
  question is for the bill; yes on tabling or recommitting
  it is against. Tabling an amendment takes no side on the
  bill, so it does not count toward one.
- **Text changed afterward** (Craig's call): not checked in
  v1, because no data shows it. The explain says so, and
  the limit is stated wherever the score shows.

## Amendment (Craig, Dec 22, 2026): the majority leader's no

`votes.rrl` gains a `when`: the Senate majority leader's no on
a failed cloture vote is absent, so it is never scored. Leaders
often vote no on a bill they support, because only the winning
side can ask for the vote again. The site shows the vote with a
note saying so. The fact is `leader_no` in
`member_procedural_votes`; who led and when comes from
congress-legislators. Such a no does not replace the leader's
earlier procedural vote on the bill, as with a failed motion to
table (confirmed by Craig the same day).

## Decisions on the votes pilot's open questions (Craig)

- **Direction, House debate rules** (Dec 22, 2026): votes on
  the rule and on the previous question count. A yes is for
  the bill, at 0.25 of a final vote.
- **Direction, motions to recommit** (Dec 22, 2026): sending a
  bill back to committee counts. A yes is against the bill and a
  no is for it, at 0.35 of a final vote. This confirms what the
  code already did.
- **Direction, motions to table an amendment** (Dec 22, 2026,
  settled Dec 23, 2026): shown and never scored. An amendment
  can help its bill or hurt it, and nothing on file says which.
  Craig first chose to count these at 0.35 once each amendment
  was labeled, then decided against labels: ten such votes sat
  on six bills a visitor could rate, and all six had a later
  final vote. The verdict screen lists every yes or no on
  killing an amendment to a rated bill, even when a final vote
  followed, with a note on why it has no score. The 0.35 tier
  stays in votes.rrl and applies to no vote.
- **Component math, procedural share** (Dec 22, 2026): beside
  final votes, procedural votes keep their own weight, up to
  25% of the votes score. With ten final votes and one 0.5
  vote at equal dials, that is 0.5 / 10.5, about 5%. The share
  is never a flat 25%. This confirms what the code already did.
- **Component math, the one-stamp limit** (Dec 22, 2026): the
  limit also holds for a member with no final votes on the
  visitor's rated bills. It is measured from the stamp their
  funding alone would earn. Funding 90, procedural 0, money at
  A lot: the score is 31.5 and the stamp stops at ON NOTICE,
  with the reason shown. This confirms what the code already
  did.
- **Published shape** (Dec 22, 2026): the votes table holds one
  row per member, vote and bill, with the side and the weight,
  and lists only the procedural votes that count. The matching
  runs in the visitor's browser, because their ratings never
  leave it. Votes that do not count are not listed; the rules
  say why.
  The table is `member_scored_procedural_votes`; a record's
  published entry, D1 table, view and ask-samples line are
  generated the way a factor's are.
- **Terminal gate, a missed final vote** (Dec 22, 2026): a
  member's procedural vote is replaced only by their own later
  final vote on the bill. A member who missed the final vote
  keeps the earlier vote, so an absence never erases a
  position. This confirms what the code already did.
- **Terminal gate, several procedural votes** (Dec 22, 2026):
  only the member's last procedural vote on the bill counts, so
  a bill counts once however many it had. This confirms what
  the code already did.
- **Terminal gate, the majority leader** (Dec 22, 2026): the
  leader's unscored no does not replace their earlier vote. A
  yes to start debate still counts when a no on ending debate
  follows it. This confirms what the code already did.

## Correction (Dec 23, 2026): votes on an amendment read as votes on the bill

The rules leave a vote to end debate on an amendment unscored,
because it is not a vote on the bill. The model that sorts roll
calls looked for the word "Amendment", and the Senate mostly
prints "Amdt.", so those votes were scored as ending debate on
the bill, at 0.5. The same gap meant no motion to table an
amendment was ever recognized. Cloture on a motion to suspend
the rules was also read as cloture on the bill. The sorting now
follows the rules as written; no weight or direction changed.
