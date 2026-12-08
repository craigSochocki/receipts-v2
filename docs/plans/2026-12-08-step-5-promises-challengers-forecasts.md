# Step 5 Implementation Plan: Forecasts, Challengers and Promises

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The verdict answers "what will they do next?" and "did they do what they said?", and a race page sets each challenger's stated positions beside the incumbent's votes. Forecasts are dotted and logged before each vote, then scored. Promises and stances are dashed statements in the candidate's own words, settled by solid votes or filings. Broken promises past a published share drop the stamp one level and say why.

**Order:** new Congress > votes > polls and funders > step 4 (live layer) > this step. Inside this step: forecasts first, then statements and challengers, then promises (choice 9).

**Architecture:** Three new families join the trusted core, each saved raw in R2 with its SHA-256 before anything reads it. Floor schedules come from the House's weekly schedule file and the Senate Daily Press Gallery's floor log. Candidate statements come from candidates' own public words, with a saved copy and an Internet Archive link. dbt builds `floor_schedule`, `forecasts`, `forecast_scores`, `statements`, `challengers`, `stances`, `promises` and `promise_marks` from published SQL rules. Forecasts are written once, before the vote, into dated create-once files; nothing rewrites a logged forecast. The AI finders write proposals only, and nothing they propose publishes until Craig approves it in the blind review queue that the polls and funders step builds.

**Tech Stack:** as the votes step. No new dependency.

**Spec:** [SPEC.md](../../SPEC.md) (Challengers, Promises vs votes, Forecasts, Scoring rules), the [step 5 scope](2026-12-07-promises-and-forecasts-scope.md), Part 2 of the [challengers and polls plan](2026-12-07-challengers-and-polls.md), the [votes plan](2026-12-07-votes.md) and [CUTOVER.md](../../CUTOVER.md).

## Decided before this plan

Craig's, from the step 5 scope (PR 43) and the challengers and polls plan (PR 33), Dec 6 and 7.

- **Promises:** from every campaign for the seat, each labeled with the year of that run. Specific promises (a bill and a yes or no) are scored from the vote; vague ones are shown, never scored; judgment ones go to the blind queue and show PENDING until reviewed. Money pledges ("no corporate PAC money") are settled by the Clean rule from filings. "Kept X of Y" on the verdict; the full list on the member's record with KEPT, VOID (struck through in red) and PENDING, "Why we paired these" and "Flag this pairing" (a prefilled GitHub issue).
- **Stamp exception:** broken promises past a published share drop the stamp one level, the stamp says why, and the promises line stays its own row.
- **Challengers:** every FEC filer for the seat, by money raised, $0 as a dash; stances from their own public words with a saved copy, SHA-256 and Internet Archive link; a statement counts when it names the bill or takes a clear side on what it does; the newest stance counts, older ones marked "changed", and "Changed after winning the primary" when a stance moved after the primary win. A challenger's match is a count, never a percent; "No stance found" is never hidden.
- **Forecasts:** for bills on the House or Senate floor schedule, by published rules (party line adjusted by similar votes and funding blocs), logged before the vote, scored after. A trained model replaces the rules only if its track record beats them. Wrong forecasts show grey. The track record sits overall and per member beside a "party line alone" baseline. The verdict shows a dotted forecast block below the record that never moves the stamp or the match percent.
- **Hard line:** never tune a forecast, a stamp or a verdict toward far-right authoritarian ends.

## What I checked (Dec 8, on each publisher's own pages)

- **The House publishes its floor schedule as a file.** docs.house.gov's "Bills This Week" has one XML file per week (`floorschedule`, with the Congress and week date). Items sit in categories: "considered under suspension of the rules", "considered pursuant to a rule", and "may be considered". Each item has the bill number (`legis-num`), its text, and add and remove dates. The file states it is public domain.
- **The Senate publishes no schedule file.** The Senate Daily Press Gallery (Senate staff, nonpartisan) keeps a dated floor log on dailypress.senate.gov: scheduled vote times, cloture filings with bill numbers, and results, usually one or two days ahead, in prose. The Senate Democratic Caucus posts a similar floor schedule, also prose, run by one party.

## Choices

All ten decided by Craig on Dec 7, one at a time on cards, with what was not chosen.

1. **When broken promises drop the stamp.** More than half of settled promises broken, with at least 3 settled. One bad vote on a short record can't move the stamp. Not chosen: a third or more broken with at least 3 settled; any 2 broken. Task 16.
2. **How the stamp says why.** The new stamp, with a small line under it: "Dropped a level: broke 3 of 5 promises", tapping to the promises list. Not chosen: the old stamp struck through beside the new one; a slip taped on the stamp. Task 17.
3. **Which vote settles a bill promise.** Final passage in the member's own chamber. Procedural votes and amendments on the bill are listed under the promise and never scored. Not chosen: any recorded vote on the bill; final passage or cosponsoring. Task 14.
4. **How long a promise stays open.** The term right after the campaign it was made in. Made again in a later campaign, it carries into that term too. Not chosen: as long as they hold the seat; the next term only, even if repeated. Task 14.
5. **Where a forecast starts.** The House schedule's own sort: suspension bills start at both parties yes, bills under a rule start at majority yes and minority no. Task 1 checks this against House roll calls since 2017 before it is locked. The idea was mine; Craig picked it after asking for a fuller explanation. Not chosen: the sponsor's party yes; each party as it voted on the most similar past bill. Tasks 1, 4.
6. **What moves a forecast off the party line.** The member's own breaks with their party on bills in the same Congress.gov policy area: more than half of at least 3 such votes flips the forecast. A letter on the other side from a funder that backed them tips a close call, where they broke a third to half of the time. Not chosen: past breaks only, with funder letters shown in the why; either signal alone. Task 4.
7. **The Senate's schedule source.** The Senate Daily Press Gallery's floor log, parsed, with a saved copy of each post behind every forecast. Not chosen: the Democratic Caucus floor schedule; House forecasts only for now. Task 3.
8. **The verdict's forecast block.** The next 3 bills by floor date, each with the likely vote and a one-line why, then "See all" and the track record link. Not chosen: every scheduled bill this week; bills like the ones the visitor rated first. Task 8.
9. **Build order inside step 5.** Forecasts, then statements and challengers, then promises, so the track record starts the week forecasts ship. Not chosen: statements and challengers first; promises first.
10. **Where step 5's screens live.** In the new app (Bills tab, verdict, member screen and a race screen), which is noindex and footer-linked until cutover, since CUTOVER.md removes the old hidden previews. This replaces scope choice 7's separate hidden pages. The app thread owns the app's existing files, so changes there are described for routing; new step 5 screen files are mine. Not chosen: separate hidden pages. Tasks 8, 12, 17.

## My calls (flagged, not asked)

- **The Senate's starting point.** The Senate has no suspension list, so a Senate forecast starts at the majority leader's party yes and the other party no, and at both parties yes when the bill has cosponsors from both parties. Task 4.
- **Which roll call a forecast is scored on.** The bill's final-passage vote in that chamber (choice 3's rule), including "suspend the rules and pass". A member absent or voting present is left unscored, never counted as wrong. Task 6.
- **The forecast that counts** is the last one logged before the roll call's start time. Earlier ones stay in the log. Task 5.
- **The funder tip waits for funder letters.** Until the polls and funders step publishes `funder_positions`, the rule runs with the tip off, and the track record page says so. Task 4.
- **Older campaigns' words come from the Internet Archive.** For a campaign before this step ships, statements come from captures of the campaign site made during that run, plus press releases and debate transcripts still online. A statement found only in memory or a news paraphrase never counts. Task 13.
- **A challenger who wins keeps their record.** Their stances become their promises for the term they won, with no second review. Task 14.
- **A reintroduced bill counts only by a reviewed link.** A promise about "H.R. 1234" in the 118th settles on its successor in the 119th only when Craig approves the link in the queue. Task 14.
- **The bottom stamp can't drop.** NOT FOR YOU with a majority broken shows "Broke 3 of 5 promises", without "Dropped a level". Task 16.
- **Money pledges settle when the term's filings do.** A pledge is VOID as soon as a filed, kept dollar breaks its part of the Clean rule, and KEPT once the term ends with it held. Task 15.

## Global Constraints

- Everything earlier steps require still holds: integer cents, `null` never `0`, a source ID on every row, create-once publishing, generated types never edited by hand.
- A forecast is never edited after it is logged. A later forecast is a new row; scoring reads the last one before the vote.
- A forecast never feeds the stamp, the match percent or any solid record; it shows dotted, apart from the record.
- A statement row keeps person, source, date, exact text, URL, a saved copy's SHA-256 and an archive link. A paraphrase is never stored as a quote.
- Every pairing of a statement to a bill shows its rule or reasoning and is disputable. Nothing an AI proposes publishes before Craig approves it in the blind queue.
- No URL is guessed (AGENTS.md); each address comes from its publisher's own page in the task that adds it.
- Each rule lives in one place in the pipeline, with a TypeScript mirror in `site/src/lib` and tests matching the Python.
- Pipeline PRs dry-run Pipeline (nightly) on the branch with real data before Craig is asked to merge (Dec 7). Related PRs are stacked with `gh stack`. A PR that touches only the site runs only site checks.
- One change per commit; docs move with the code; US spelling; no em-dashes.

## Review Focus

1. **A forecast written after the vote.** Every scored forecast's `logged_at` is before the roll call's start; anything else blocks the publish. Pinned in Task 5.
2. **A forecast that moved the record.** No verdict, stamp or match figure reads `forecasts`. Pinned in Task 8.
3. **A promise settled by a procedural vote.** Only final passage in the member's chamber settles it. Pinned in Task 14.
4. **A promise judged outside its window.** A vote outside the term the promise covers never settles it. Pinned in Task 14.
5. **A stamp dropped on a thin record.** Fewer than 3 settled promises never moves the stamp. Pinned in Task 16.
6. **An unreviewed pairing published.** Same rule and test as the polls and funders step's queue. Pinned in Task 11.
7. **A reviewer who can see the name.** The queue hides name, party and state for promises and stances too. Pinned in Task 11.

---

# The tasks

## File structure

| Path | Responsibility |
| --- | --- |
| `pipeline/schedule/fetch_house.py`, `fetch_senate.py` | weekly House XML and Press Gallery posts, saved raw |
| `pipeline/dbt/models/staging/stg_house__floor_schedule.py`, `stg_senate__floor_log.py` | parse into scheduled items |
| `pipeline/dbt/models/published/floor_schedule.sql` | one row per scheduled bill per chamber |
| `rules/models/forecasts/party_line.sql`, `forecast.sql` | the starting point and the adjustments (choices 5, 6) |
| `pipeline/forecasts/log.py` | appends forecasts to dated create-once files before each vote |
| `rules/models/forecasts/forecast_scores.sql`, `track_record.sql` | scoring and the baseline |
| `pipeline/statements/` | saved copies, SHA-256 and archive submissions |
| `pipeline/dbt/models/published/statements.sql` | the shared statements table |
| `rules/models/challengers/roster.sql`, `stances.sql` | challengers and their counted stances |
| `pipeline/finders/stances.py`, `promises.py` | the AI finders; proposals only |
| `rules/models/promises/promises.sql`, `promise_marks.sql`, `money_pledges.sql` | sorting, settling, KEPT, VOID, PENDING |
| `rules/models/verdict/promise_stamp.sql` | the stamp rule (choice 1) |
| `site/src/lib/promiseStamp.ts`, `forecast.ts` | TypeScript mirrors with matching tests |

# Part A: forecasts

### Task 1: Check the starting point against history (choice 5)

**Files:** `pipeline/schedule/fetch_house.py` (backfill mode), `rules/models/forecasts/party_line.sql`, `docs/forecasts/party-line-check.md`, tests.

**Interfaces:** join each suspension or rule item to the bill's House passage vote in the week it was scheduled, and report by Congress and category how often the starting point got each member's yes or no right, beside two other starting points: the majority yes and minority no on every bill (the same rule without the suspension split), and each party as most of it actually voted (a ceiling no rule can beat, since it reads the result). If the starting point does worse than the majority line, stop and bring the numbers to Craig before Task 4. The check runs on the Congresses whose votes the votes step has fetched: the 119th now, back to the 115th once older Congresses land.

- [ ] **Step 1: Failing tests:** a fixture week's suspension item maps to its roll call; a rule item starts at majority yes, minority no; a bill that never got a vote is left out.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Take the weekly file addresses from docs.house.gov's own pages; build.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS; write the check's figures into the doc.
- [ ] **Step 5: Commit.** `Check the forecast starting point against past House votes`.

### Task 2: House floor schedule

**Files:** the registry entry, `fetch_house.py`, `stg_house__floor_schedule.py`, `published/floor_schedule.sql`, tests.

**Interfaces:** the current week's file is fetched nightly and in the hourly votes-only run, saved raw when its checksum changes. `floor_schedule`: `chamber`, `congress`, `week_date`, `bill_key`, `category` (`suspension`, `rule`, `may_be_considered`), `added_on`, `removed_on`, `source_url`, `saved_sha256`. Items that aren't bills (a rule's own resolution) keep their row with `bill_key` null and get no forecast.

- [ ] **Step 1: Failing tests:** a removed item keeps its row with `removed_on`; "H.R. 4795." parses to its bill key; a changed file writes a new raw copy.
- [ ] **Steps 2 to 4:** Run (FAIL), build, run then the nightly dry run (PASS).
- [ ] **Step 5: Commit.** `Read the House floor schedule`.

### Task 3: Senate floor log (choice 7)

**Files:** the registry entry, `fetch_senate.py`, `stg_senate__floor_log.py`, tests.

**Interfaces:** each new Press Gallery post is saved raw. The parser keeps only lines that name a bill number and either a scheduled vote time or a cloture filing, and writes them into `floor_schedule` with `chamber` `S` and `category` `cloture_filed` or `vote_scheduled`. Nominations are skipped. A post the parser can't read is kept and counted, never guessed. Before the first fetch, the task reads the site's terms and records them in the registry.

- [ ] **Step 1: Failing tests:** a fixture post with a cloture filing on a bill yields one row; a nomination yields none; an unreadable post is counted, not dropped.
- [ ] **Steps 2 to 4:** Run (FAIL), build, run then the nightly dry run (PASS); record how many posts parsed.
- [ ] **Step 5: Commit.** `Read the Senate Press Gallery floor log`.

### Task 4: The forecast rule (choices 5, 6)

**Files:** `party_line.sql`, `forecast.sql`, `rules/README.md`, `site/src/lib/forecast.ts`, tests.

**Interfaces:** per scheduled bill and serving member: `start_side` from choice 5 (House) or the Senate start (my call); `similar_votes` and `breaks` from the member's final-passage votes on bills in the same policy area in the current and previous Congress; `funder_letter_side` from approved `funder_positions` of funders that backed them (the votes plan's funder rule); `forecast_side`; `rule_version`; and a `why` line built from those columns, never written by an AI. Flip when breaks are more than half of 3 or more; tip when breaks are a third to half and a backing funder's letter is on the other side. Independents use the party they caucus with.

- [ ] **Step 1: Failing tests:** 3 breaks of 5 flips; 2 of 5 plus an opposing funder letter flips; 2 of 5 with no letter stays; 1 of 2 never flips; the TypeScript mirror gives the same sides on the same fixtures.
- [ ] **Steps 2 to 4:** Run (FAIL), build, run (PASS).
- [ ] **Step 5: Commit.** `Publish the forecast rule`.

### Task 5: Log forecasts before the vote

**Files:** `pipeline/forecasts/log.py`, the nightly and hourly workflows' publish step, tests.

**Interfaces:** each run appends every new or changed forecast to a dated, create-once file in R2 with `logged_at`. Nothing is rewritten. A blocking check fails the publish if any forecast for a roll call has `logged_at` after the roll call's start.

- [ ] **Step 1: Failing tests:** an unchanged forecast isn't logged twice; a changed one adds a row; a forecast logged after its vote blocks the publish.
- [ ] **Steps 2 to 4:** Run (FAIL), build, run then the nightly dry run (PASS).
- [ ] **Step 5: Commit.** `Log forecasts before each vote`.

### Task 6: Scoring and the track record

**Files:** `forecast_scores.sql`, `track_record.sql`, tests.

**Interfaces:** each forecast scores right or wrong on the bill's final-passage roll call in that chamber, from the last forecast logged before it. Present and not voting stay unscored. The track record gives, overall and per member, the share right beside the share "party line alone" (the start side, no adjustments) would have got right, with how many votes each rests on.

- [ ] **Step 1: Failing tests:** a not-voting member is unscored; the baseline uses the start side; per-member counts add up to the overall.
- [ ] **Steps 2 to 4:** Run (FAIL), build, run (PASS).
- [ ] **Step 5: Commit.** `Score forecasts and publish the track record`.

### Task 7: Screen files

**Files:** `screens/forecast_screens.sql`, the generated types, tests.

**Interfaces:** `upcoming/1` (scheduled bills, each with each member's dotted forecast and the chamber by bloc), `upcoming` on each member's file (next 3 by floor date, then the count), and `track-record/1`.

- [ ] **Step 1: Failing tests:** a member file lists 3 forecasts in floor-date order and the full count; a scored forecast leaves `upcoming`.
- [ ] **Steps 2 to 5:** as above. Commit: `Add forecast screen files`.

### Task 8: Forecast screens (choice 8)

**Files:** new app screens for the Bills tab's Upcoming list and the track record page; the verdict's forecast block, described for the app thread to route.

**Interfaces:** everything dotted. The verdict block: "Coming up", next 3 by floor date, each with likely vote and the why line, then "See all" and "Track record". Wrong forecasts show grey on the track record. No verdict figure reads forecast data (a test greps the verdict module's imports).

- [ ] **Step 1: Failing tests (Playwright on the site check):** the block shows 3 rows and both links; the stamp and percent are the same with and without forecasts.
- [ ] **Steps 2 to 5:** as above. Commit: `Show forecasts in the app`.

# Part B: statements and challengers (PR 33, Part 2)

### Task 9: Statements table (PR 33 Task 10)

As PR 33 Task 10, plus `campaign_year` (the run a statement belongs to) and `source_kind` `speech`. Each page is saved raw with its SHA-256 and submitted to the Internet Archive when found; the task reads the Archive's own pages for how to submit and its limits before the first submission.

### Task 10: Challenger roster (PR 33 Task 11)

As planned: every FEC filer for each seat in the current cycle, by money raised, $0 as a dash, dropped once the FEC or the official result shows a withdrawal or primary loss.

### Task 11: Stance finder, review and changed stances (PR 33 Task 12)

As planned, reusing the polls and funders step's blind queue (`review_decisions.csv`, `item_kind` `stance`) with names, party and state redacted.

### Task 12: Race screen (PR 33 Task 13)

As planned, as a new app screen rather than `/receipts/race` (choice 10).

# Part C: promises

### Task 13: Promise finder and sorting

**Files:** `pipeline/finders/promises.py`, `promises.sql`, tests.

**Interfaces:** from `statements` in each campaign window (from the candidate's FEC filing for that election to election day, my reading of "campaign"), the finder proposes promises and sorts each as `specific` (names a bill and a yes or no), `money` (a pledge the Clean rule can settle) or `judgment`. Vague statements are kept and shown, never proposed. All go to the queue as `item_kind` `promise`.

- [ ] **Step 1: Failing tests:** "I'll vote for H.R. 1234" is specific; "I'll fight big pharma" is never proposed as specific; a statement outside its campaign window isn't a promise.
- [ ] **Steps 2 to 5:** as above. Commit: `Find and sort promises`.

### Task 14: Settling bill promises (choices 3, 4)

**Files:** `promise_marks.sql`, tests.

**Interfaces:** an approved specific promise is KEPT or VOID on the member's final-passage vote in their chamber during the term it covers, and PENDING with no such vote yet. A repeat in a later campaign carries it into that term. Procedural and amendment votes on the bill are listed, never scored. A challenger who wins carries their stances in as promises; a reintroduced bill links only by an approved queue row.

- [ ] **Step 1: Failing tests:** a cloture vote doesn't settle; a passage vote two terms later doesn't settle an unrepeated promise; a repeated promise settles in the later term; absent stays PENDING.
- [ ] **Steps 2 to 5:** as above. Commit: `Settle bill promises from final-passage votes`.

### Task 15: Money pledges

**Files:** `money_pledges.sql`, `rules/seeds/pledge_kinds.csv` (pledge wording kind, the Clean rule part it maps to), tests.

**Interfaces:** each approved money pledge maps to the Clean rule part it names (corporate PAC, AIPAC, outside spending), and the term it covers picks Clean or Career Clean (scope choice 2). VOID on the first filed, kept dollar that breaks it, with the filing linked; KEPT when the term ends with it held; PENDING before.

- [ ] **Step 1: Failing tests:** a refunded-in-full gift doesn't break it; a party committee's spending doesn't; one kept corporate PAC dollar does, and links its filing.
- [ ] **Steps 2 to 5:** as above. Commit: `Settle money pledges with the Clean rule`.

### Task 16: The stamp rule (choice 1)

**Files:** `promise_stamp.sql`, `site/src/lib/promiseStamp.ts`, `rules/README.md`, tests.

**Interfaces:** with 3 or more settled promises and more than half VOID, the stamp drops one level. NOT FOR YOU can't drop and shows "Broke X of Y promises". The verdict is computed on the phone, so the mirror applies the drop there from the member file's counts.

- [ ] **Step 1: Failing tests:** 2 of 3 drops; 2 of 4 doesn't; 2 of 2 doesn't (fewer than 3); the bottom stamp stays; Python and TypeScript agree.
- [ ] **Steps 2 to 5:** as above. Commit: `Publish the promise stamp rule`.

### Task 17: Promise screens (choice 2)

**Files:** the member screen's promises list and the verdict's promises line and stamp line, described for the app thread to route; the queue's promise view inside the existing queue.

**Interfaces:** "Kept X of Y promises they've voted on"; under a dropped stamp, "Dropped a level: broke X of Y promises", tapping to the list. Each promise: the dashed quote with source, date and campaign year, the solid vote or filing, KEPT, VOID (struck in red) or PENDING, "Why we paired these", and "Flag this pairing" opening a prefilled GitHub issue.

- [ ] **Steps 1 to 5:** Playwright tests for each mark and the stamp line; build; commit `Show promises in the app`.

### Task 18: Docs

SPEC.md, `rules/README.md` and the Methodology page describe every rule above in plain words, with its version. README status is described for the cutover thread to route.

## Future work

- **A trained forecast model**, only if its track record beats the published rules (Dec 6).
- **Our own candidate survey** and **district voter estimates** (PR 33).
- **Promises judged by people beyond Craig** once volunteers exist (Dec 6).

## Open risks

- **The suspension check may fail.** Task 1 stops for Craig if it does.
- **The Press Gallery log is prose.** A change in its wording breaks the parser; unreadable posts are counted on the track record page so the gap shows.
- **Few promises name a bill.** Most campaign words are issue-level and never scored; the promises line says how many it rests on.
- **Old campaign sites may have no captures.** A campaign with none shows "No saved campaign pages found" rather than zero promises.
