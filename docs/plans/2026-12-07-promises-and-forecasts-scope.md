# Step 5 Scope: Promises, Challengers and Forecasts

High-level scope only. A detailed task plan comes later, the way the
votes and challengers plans did. Builds after the polls and funders
step and step 4 (live layer).

**Goal:** the verdict answers "did they do what they said?" and "what
will they do next?", each drawn in its own style. Promises are dashed
statements settled by solid votes or filings. Forecasts are dotted
and always kept apart from the record.

## Already decided

- **Promise sorting (Dec 6):** specific promises (tied to a bill ID
  and a yes or no) are scored automatically from the vote; vague ones
  are shown, never scored; judgment ones go to Craig's blind review
  queue. Only specific promises go live at first; judgment ones show
  PENDING until reviewed, most-visited members first.
- **Promise display (Dec 6):** "Kept X of Y" in the verdict, the full
  list on the record, VOID (struck through in red), KEPT and PENDING,
  "Why we paired these", and "Flag this pairing" opening a prefilled
  GitHub issue.
- **Challengers (PR 33, Part 2):** stances from candidates' own words,
  saved copy plus SHA-256 plus Internet Archive link, newest stance
  counts, "Changed after winning the primary". They share the
  statements table, the finder and the review queue with promises.
- **Forecasts (Dec 6):** published rules (party line, adjusted by
  similar votes and funding blocs), logged before the vote, scored
  after; a trained model replaces the rules only if its track record
  beats them. Wrong forecasts show grey. Funder positions come from
  funders' own letters (PR 33).

## Choices

All decided by Craig on Dec 7, one at a time, on cards.

1. **Which promises count: every campaign.** Statements from each run
   for the seat, each labeled with the year of that run. Not chosen:
   the last campaign only; anything said anytime, in office included.
2. **Money pledges are checked automatically.** A pledge like "no
   corporate PAC money" maps to the Clean rule (rules/README.md), and
   filings mark it KEPT or VOID with no judgment call. Which mark settles it (Clean or Career Clean) follows the term the
   promise covers, my reading. Not chosen: the review
   queue; not counting them. The idea was mine.
3. **Broken promises can move the stamp.** A published rule drops the
   stamp one level when broken promises pass a set share of those
   settled. The stamp says why it moved, and the promises line stays
   its own row. This is a written exception to "never one blended
   number" (SPEC.md updated). The share is set in the detailed plan.
   Not chosen: own line only (my pick); a visitor toggle.
4. **Forecasts cover bills on the floor schedule.** Bills set for a
   House or Senate floor vote, so each forecast is scored within days.
   The schedule source is checked on its publisher's own page in the
   detailed plan. Not chosen: swipe-card bills only; every bill that
   clears a committee.
5. **The track record sits beside a baseline.** Overall and per
   member, next to how often "party line alone" would have been
   right. This is the same test a model must pass to replace the
   rules. Not chosen: one overall score; per member only. The
   baseline was mine.
6. **The verdict shows a full forecast block.** Each upcoming bill
   with the member's likely vote and why, dotted, below the record.
   It never changes the stamp or the match percent (my reading, to
   keep dotted apart from solid). Not chosen: keep forecasts off the
   verdict (my pick); a one-line "Coming up" link.
7. **What ships: hidden pages**, `noindex` and linked in the footer's
   preview group: a promises page per member, a forecasts page with
   the track record, the race page from PR 33, the verdict's promises
   line, stamp rule and forecast block, and promise pairings in the
   review queue. Not chosen: data and review queue only; going public.

## Rough shape of the work

1. Shared statements table and finder (with challengers): saved copy,
   SHA-256, archive link, AI-proposed bill links.
2. Promises: sorting, automatic scoring from votes and filings, money
   pledges through the Clean rule, review queue pairings, the stamp
   rule.
3. Challengers: PR 33 Part 2 as planned.
4. Forecasts: floor schedule reader, rules logged before each vote,
   scoring after, track record with the baseline.
5. Hidden pages and the verdict's new blocks.

## Open for the detailed plan

- The share of broken promises that moves the stamp, and its wording.
- The floor schedule source for each chamber.
- How many forecasts the verdict block shows, and in what order.

## After step 5

Craig, Dec 7: "There's probably another step here which would be an
audit of the entire app and its codebase/architecture/design etc to
ensure that it does what we want it to, and is as efficient and well
designed organized and implemented as possible." That audit is a step
of its own after step 5, not part of this scope.
