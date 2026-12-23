# The verdict: values-weighted, v0

How the "does my politician deserve another term?" verdict should
be computed. Design approved by Craig on Dec 9, 2026, in chat,
including the four decisions recorded at the end of this note.
**Not yet built.** README.md describes the verdict as it stands
today (a match score over the bills a visitor rates, with money
shown beside it and never inside it); this note is the spec for
changing it. The language the computations will be written
in — one rules file per factor, compiled into the models,
tests, and site spec — is specified in RRL.md.

## Why

The verdict is the app's central answer, and today it is computed
from the visitor's bill ratings alone: the How We Know page states
that money never changes the score. The end-state design (the
prototype, and SCOPING.md) promises the opposite: a verdict
computed per visitor from a declared values profile, with funding
as a strong signal among others. Until the score itself carries
the visitor's values and the member's money, the app is a
bill-matching tool with money displayed next to it, not the
product the design describes.

## The flow

The swipe flow does not change. The visitor rates bills, picks
their member, and gets a verdict — first under a published default
profile (below), with a "Make it yours" panel of dials on the
result that recomputes the verdict live as they move. The profile
persists in the visitor's browser; there are no accounts yet.

## The dials

Two kinds, all of them importance weights. Direction never comes
from a dial: on issues it comes from the visitor's own swipe on
each bill, and on money from the project's published stance that
tracked money counts against a member.

- **The money dial** — one dial, four stops: Not at all / A
  little / A lot / It's decisive. It sets the funding factor's
  weight in the blend: 0% / 15% / 35% / 55%. Votes take the
  remainder.
- **Five issue dials**, mapped from the CRS policy areas carried
  in `bill_details.policy_area`: Health · Guns · Immigration ·
  Taxes & the economy · Democracy & government. Each is a weight
  from 0 to 4 applied inside the votes factor: a rated bill in a
  cluster counts (1 + its dial) times an unweighted bill. Bills
  with no policy area, or in an area outside the five clusters,
  count at weight 1.

The dial set is curated and published. No dial tunes a verdict
toward authoritarian ends (Craig's values floor, Dec 5, 2026).

## The factors

**Votes (0–100)** has two components, always shown as separate
lines with their weights stated, never as one blended percent:

- *Passage* — the match score as computed today (the member's
  position against the visitor's rating, per bill), with each
  rated bill weighted by its issue dial.
- *Procedural* — the member's procedural votes on measures the
  visitor rated, scored under the rules Craig set in the Learn
  spec the same day (Dec 9, 2026): a procedural vote scores only
  if it was a terminal gate (no later passage vote by the
  member on the measure), the member cast no later contradicting vote on the
  same measure, and the measure's text did not materially change
  after it. Weights are tiered by how directly the vote decided
  the measure's fate — 0.5 / 0.35 / 0.25 / 0.15 against passage
  at 1.0, per the Learn spec's table. Procedural is capped at
  25% of the votes factor's weight, and procedural votes alone
  cannot move the stamp more than one level; when they move it,
  the stamp says why. Every scored procedural vote displays its
  gate, what happened next, and any public statement the member
  made about it, marked as a statement, not a fact.

**Funding (0–100)** is computed from the published marks record
and the candidate totals, and from nothing else:

    funding = 100 × (1 − dirty share)
    dirty share = (corporate PAC kept + AIPAC kept + UDP for)
                  ÷ total raised

where total raised is the candidate's individual itemized +
individual unitemized + committee contributions. A member whose
mark is no_money has no funding factor: the blend renormalizes
to votes alone and the result says so. The funding score is a
published fact with its inputs, under a plain-words rule, the
same pattern `member_marks` already uses — Python decides it,
the site only displays it.

**The blend:**

    verdict = votes × (1 − w) + funding × w,   w from the money dial

The stamps do not change: over 85 EARNED IT, 50–85 ON NOTICE,
under 50 NOT FOR YOU.

**Worked example** (sample figures, labeled as such): a member
matches the visitor's ratings at 88 on passage, and 40% of their
money is tracked money, so funding scores 60. With the money
dial at Not at all, the verdict is 88 — EARNED IT. At A lot
(w = 35%): 88 × .65 + 60 × .35 = 78 — ON NOTICE. At It's
decisive (55%): 73 — ON NOTICE. The dial cannot manufacture a
verdict, but it can cost a dirty-money member the top stamp.

## The result screen

The stamp, then the factor lines with the visitor's weights
printed on them ("Votes 88, weighted 65% · Funding 60, weighted
35% · Money dial: A lot"), the passage and procedural lines
shown separately inside Votes, and each line expandable into the
evidence that already exists: the bill-by-bill match and the
member's money ledger with its marks. Promises and conduct
appear as lines marked **not scored yet**. The full formula,
including the funding formula and the default profile, publishes
on the method page.

## The default profile

Money dial at A lot (35%); every issue dial at its middle (2).
This default is a published choice, named as the house default
on the method page with its reasoning — not a neutral setting
pretending to be one.

## Out of scope for v0

Promises and conduct scoring (their data — the promises ledger,
the statements corpus — does not exist yet); like/dislike
reactions teaching the profile; accounts and profile sync; the
Stink score, which still needs its own published formula.

## Build order

1. **Bills remodel step 3 first** (BILLS_MODEL.md): votes
   published for all roll calls. Procedural votes are not
   published today, so the procedural component has nothing to
   score until this lands. One requirement this design adds to
   step 3: every published roll call needs a kind precise enough
   to place it in the Learn spec's tier table (passage, and the
   procedural kinds distinguished), not only the swipe kinds.
2. **The funding factor**: publish the score and its inputs from
   the marks record, with its rule in plain words.
3. **The verdict screen**: the dials, the two-component votes
   factor, the blend, and the method-page formula.

## Decisions recorded (Craig, Dec 9, 2026)

- Dial set: the money dial plus the five issue clusters above.
- Funding formula: share of money raised, as written here (the
  tier-based alternative — the Balanced clean rule as the
  score's spine — was considered and not chosen).
- Default profile: money at A lot (35%), issue dials at the
  middle.
- Profile placement: after the first verdict, on the result,
  not before the swiping.
- Procedural votes: scored, inside the votes factor, under the
  gates, tiers, and caps above (decided in the Learn spec
  session, same day).

## Decisions recorded (Craig, Dec 22, 2026)

- A member whose only votes on the visitor's rated bills are
  procedural is scored on those votes alone. The 25% cap applies
  whenever a final vote stands beside them, and has nothing to
  cap when none does. This is mostly the Senate, where a bill
  the House passed often stops at cloture.
- The Guns dial covers bills whose title or summary mentions
  guns, picked by a published word list, because the CRS policy
  areas have no guns category.
- The Senate majority leader's no on a failed vote to start or
  end debate is shown with a note and not scored. Only the
  winning side can ask for the vote again, so leaders often vote
  no on a bill they support. The record does not say why any one
  vote was cast, so the note says "may". It does not replace the
  leader's earlier procedural vote on the bill. Who led and when
  comes from congress-legislators.

The word list and the CRS areas under each of the other dials
live in `rules/models/votes/bill_issues.sql`. The list is matched
against the titles and the summary's first sentence, the parts a
visitor's card shows, so one section of a long bill cannot make
it a guns bill.
