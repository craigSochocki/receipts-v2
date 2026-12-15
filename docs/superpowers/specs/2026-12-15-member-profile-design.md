# Member profile design

Approved by Craig, Dec 15, 2026 ("Looks right" on the greyscale mockups). Source: the Claude Doc "Member profile
design" (https://claude.ai/artifact/UonWjeEDC9EmfqRVRN6QGS). Plans built from it live in `docs/plans/`; build
decisions go in `docs/decisions.md`.

## Why

Craig: "This should give voters a strong sense of who this person is and how they behave." The profile is a portrait
drawn from the record. It is not the verdict.

## Goals

- A voter understands, within a minute, how this member behaves: who funds them, what those funders wanted, how the
  member voted, and what they promised.
- Every claim taps through to the filing, vote or statement behind it.

## Non-goals

- No verdict on the profile. The verdict stays its own front door.
- No new design system. It uses the locked receipt look.

## Anti-goals (a failure even if it works)

- Any sentence that guesses at motive ("took money to vote no"). Behavior with evidence only.
- Any claim without a record behind it.
- Tuning anything toward fascist or far-right authoritarian ends (the standing hard line).

## Decided (Craig, Dec 15)

- Layout: ~~side by side with the challenger~~ (changed Dec 15, see "Landing view" below). The comparison with the
  challenger, record against record, sits behind a toggle.
- Top: a short AI-written portrait, a citation on every claim. Rebuilt nightly. A claim is published only where two AI
  reads agree, labeled as AI-written.
- Under the portrait: a strip of badges for endorsements and committee seats.
- Rows: funders first. Under each funder: the votes on bills it lobbied on, a "voted their way X of Y" tally, and the
  promises and positions that match what it asked for.
- Promises and stated positions show apart: solid = vote, dashed = statement. AI reads tag each (PR 235 log).

## Approaches considered

1. All at once: one big build, nothing to see for a while.
2. In slices (picked): page and funder rows from data already in the pipeline, then the portrait, then the badges once
   their data lands. Something real to look at early.
3. Portrait first: fastest to "who they are", but little record to cite until rows exist.

## Slices

1. Page and funder rows: member page, challenger column (empty state until one files), funder rows with votes and
   tally. Uses FEC and votes data already fetched. Needs lobbying disclosures for "what the funder wanted" if not
   already fetched.
2. Portrait: nightly generation, two reads, per-claim citations to record rows, AI-written label.
3. Badges: new data for endorsements and committee seats.

## Constraints

- Filings are ground truth, exact figures. Every row keeps its source id for the filing link.
- Phone first, 390px. Proof of a screen is a screenshot at 390px.
- Sketch before anything new on screen; preview link and Craig's OK before a new screen merges.
- Pipeline PRs merge on a green real-data dry run.

## Calls Claude made (Craig can change)

- Funder order: by total given, top 10 shown, the rest behind "Show all".
- Where a funder lobbied on no bill the member voted on, the row shows the money and "no matching votes yet".
- A portrait claim the two reads disagree on is dropped, not queued for review.
- On phones narrower than 360px the side-by-side columns stack.

## Left to the builder

- Data sources for lobbying, committees and endorsements.
- How portrait citations point at record rows.
- Page routes and file layout.

## Reaching the profile and endorsements

- Endorsements that count: groups, unions and elected officials. Newspapers are left out.
- A voter reaches the profile anywhere a member's name shows: the verdict, Explore, the story, the ledger and search.
  Every member name is a link.

## Landing view (changed Dec 15)

Craig: "explore should be less about the challenger comparison and more about the candidate overall. We should be able
to toggle to see a comparison, but that shouldn't be the main landing view." He picked "Overview, then sections".

- Header: name, party, seat, incumbent.
- A two-option toggle near the top: "Profile" (default) and "Compare with challenger". Compare shows the side-by-side
  view from slice 1. Shown only once a challenger has filed; before that, one line says none has filed yet.
- Overview: portrait and badge strip (only once their data exists), then key numbers: raised, votes cast, promises
  kept, breaks with party. A number shows only when real data backs it; nothing shows as an empty placeholder.
- Sections, one each: funders (the slice 1 rows, member only), votes, promises and positions (shown apart),
  committees, endorsements. A section shows only where its data exists.
