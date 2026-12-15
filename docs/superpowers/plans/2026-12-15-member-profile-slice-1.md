# Member profile, slice 1: page and funder rows. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A profile page per sitting member that lists who funds them (committees, biggest first) and, under each
funder, how the member voted on the bills that funder lobbied on, beside the challenger's money from the same funder.

**Architecture:** One new dbt screen model, `profile_screens`, writes `profiles/<candidate_id>.json` from published
tables (contributions, seats, candidates, candidate_totals, votes, roll_calls, bill_details) and the lobbying rule
`bill_lobbying`. A pure TypeScript builder renders it on a new app page, `/receipts/app/profile?id=`. A follow-up PR
points every member name at the profile.

**Tech Stack:** dbt on DuckDB, Python dataclasses for screen contracts, Astro + TypeScript, Vitest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-15-member-profile-design.md`

## Global Constraints

- Filings are ground truth, exact figures. Money is integer cents. Every row keeps its source id for the filing link.
- Behavior with evidence only, never a member's motive. No sentence says why a member voted.
- A lobbying filing says a client lobbied on a bill, never for or against (`rules/models/lobbying/bill_lobbying.sql`).
  So "voted their way X of Y" cannot be computed from data the pipeline holds; slice 1 shows the votes and says the
  funder's side is not in the filings.
- Promises and positions are not published yet (decisions.md: "No screen shows promises yet"); slice 1 leaves them
  out of funder rows.
- Phone first, 390px; below 360px the two columns stack.
- Placeholder data is labeled PLACEHOLDER wherever rendered.

## Review Focus

1. A member no committee gave to: the page shows the alone/empty state with dashes, not $0.00.
2. A funder that lobbied on bills the member never voted on: the row shows money and "No matching votes yet".
3. No challenger has filed (or the Senate seat is not up): the profile shows alone, no empty second column.
4. A challenger got nothing from a funder: the challenger cell shows a dash, not $0.
5. A refund netting a funder to zero or below: that funder is left out (matches `member_screens` givers rule).

---

### Task 1: `profiles/<id>.json` screen (pipeline)

**Files:**
- Create: `pipeline/dbt/models/screens/profile_screens.sql`
- Modify: `pipeline/dbt/models/screens/_screens.yml`, `pipeline/model/screens.py`, `pipeline/publish/snapshot.py`,
  `site/src/lib/screens.generated.ts` (regenerated), `docs/decisions.md`
- Test: `pipeline/tests/test_dbt_profiles.py`, `pipeline/tests/test_snapshot.py`

**Interfaces:**
- Produces: `ProfileScreen` (schema `profile/1`): `candidate_id, display_name, party, state, district, is_incumbent,
  filed_thru, lobbying_retrieved_on, challenger: ProfileChallenger | None, other_challengers: int,
  funders: tuple[ProfileFunder, ...]`.
  `ProfileChallenger`: `candidate_id, display_name, party, raised_cents: int | None`.
  `ProfileFunder`: `committee_id, name, amount_cents, gift_count, gifts: tuple[ProfileGift, ...],
  challenger_amount_cents: int | None, lobbied_bill_count: int, bills: tuple[ProfileBill, ...]`.
  `ProfileGift`: `source_id, contribution_date, amount_cents, image_number`.
  `ProfileBill`: `bill_key, title, congressgov_url, filings: tuple[str, ...], votes: tuple[ProfileVote, ...]`.
  `ProfileVote`: `roll, vote_date, question, position, source_url`.
- Rules: one file per seated member with a candidate ID. Funders are committees (`donor_committee_id` not null),
  memos left out, refunds netted, kept when the net is above 0, biggest first. Bills are the funder's
  `bill_lobbying` rows that the member cast a vote on (roll calls with `swipe_kind` passage, concur,
  conference_report or veto_override); `lobbied_bill_count` counts every bill the funder lobbied on. Challenger: the
  non-incumbent in the same House race (or, for a senator whose seat's class is up this cycle, the same state's
  Senate race) who raised the most; none when no one raised anything.

- [ ] Step 1: Write `test_dbt_profiles.py` with a world that seats P000001 as H6XX01001 and adds an LDA filing by
  "PLACEHOLDER CORPORATION" naming "H.R. 9999". Tests: the PAC C90000101 row lists $10.00 (1000 cents) with its
  FEC source id; its bill 119-hr-9999 holds the member's House roll 2 "no" with the clerk link and the lda.gov filing;
  the challenger is H6MI02257; a member no committee gave to has `funders == []`.
- [ ] Step 2: Run `pytest pipeline/tests/test_dbt_profiles.py -m dbt`; expect fail (no model).
- [ ] Step 3: Add the dataclasses, `SCREENS["profile_screens"]`, the `PROFILE` shard pattern
  (`profiles-<state>`, `-<district>`, `-<candidate>`), the yml entry and the model.
- [ ] Step 4: Run the new tests, `test_screens.py`, `test_snapshot.py`; expect pass. Regenerate the TS types.
- [ ] Step 5: Commit; open PR; real-data dry run; merge on green with the head checked against the dry-run commit.

### Task 2: profile page (site)

**Files:**
- Create: `site/src/lib/app-profile.ts`, `site/src/lib/app-profile.test.ts`, `site/src/pages/receipts/app/profile.astro`
- Modify: `site/src/styles/` (the app sheet) for `.pf-row` two columns, stacking under 360px

**Interfaces:**
- Consumes: `ProfileScreen` from `screens.generated.ts`.
- Produces: `renderProfile(screen: ProfileScreen, shown: number = 10): string`.

- [ ] Step 1: Tests: header names member and challenger; alone state reads "No challenger has filed yet"; a funder
  row shows money, gift links (`filingLink`), each vote as "Voted no · House roll 2" with the clerk link, the bill's
  lda.gov filing links, and "Which way the funder wanted isn't in lobbying filings"; a funder with bills but no
  votes shows "No matching votes yet"; only 10 rows before "Show all N funders"; challenger cell shows a dash.
- [ ] Step 2: Run `npx vitest run src/lib/app-profile.test.ts`; expect fail.
- [ ] Step 3: Implement the builder and page (reads `profiles/<id>.json`, the Show all button re-renders).
- [ ] Step 4: Tests pass; `npm run build`; report the Pages preview URL. Waits for Craig's OK.

### Task 3: every member name links to the profile (site)

**Files:** the builders that print a member's name and link it to `/receipts/app/member`: find with
`rg "receipts/app/member\?id" site/src`. Their tests.

- [ ] Step 1: Change each test's expected href to `/receipts/app/profile?id=`; run; expect fail.
- [ ] Step 2: Point the links at the profile; the profile links to the member page for every gift.
- [ ] Step 3: Tests pass; commit; PR stacked on Task 2's branch.
