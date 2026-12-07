# Challenger Stances and Polls Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three parts of the verdict that have no data yet get it. Challengers get stated positions on the bills a visitor rated, each sourced and drawn dashed, so the challenger ledger compares them with the incumbent bill by bill. Polls give "Who got their way?" and the verdict's "when voters and funders disagreed" line their voters' side, cited and labeled apart from visitor reactions. Funders' own published letters give it the funders' side.

**Order:** new Congress step, votes, then this plan's Part 1 (polls and funder positions) as its own step, then step 4 (live layer), then step 5, where Part 2 (challenger stances) joins promises and forecasts. Craig, Dec 7 (choice 10).

**Architecture:** Three new families join the trusted core, each saved raw in R2 with its SHA-256 before anything reads it. Polls come from the CES files on Harvard Dataverse and from Transparency Initiative pollsters' own release pages. Funder positions come from funders' own published letters and testimony. Candidate statements (Part 2) come from candidates' own public words. An AI finds letters, polls and statements and proposes how each matches a bill; nothing it proposes publishes until Craig approves it in the blind review queue. dbt builds `polls`, `voters_side`, `funder_positions` and `voters_vs_funders` from published SQL rules.

**Tech Stack:** as the votes step. The AI search runs in GitHub Actions on Workers AI through the AI Gateway already set up for the ask box; no new dependency.

**Spec:** [SPEC.md](../../SPEC.md) (Challengers, Voters vs funders, Scoring rules, Data rules), the [votes plan](2026-12-07-votes.md) and the [Congress turnover plan](2026-12-07-congress-turnover.md).

## Decided before this plan

Craig's, Dec 6 unless dated.

- **Challengers:** one ledger, two columns, bill by bill; stated positions in dashed boxes, each linked to where it was said, plus top funder and exact amount; a challenger's match is a count ("3 of 4 stated positions match you"), never a percent; a bill with no known position shows "No stance found", never hidden.
- **Voters vs funders:** cited polls and visitor reactions, always labeled apart; "Who got their way?" split bar on decided bills where voters and funders wanted opposite things; the verdict shows "When voters and funders disagreed: Funders X, Voters Y".
- **Visual language:** solid = vote, dashed = statement, dotted = forecast.
- **Statements are stored as filed:** person, source, date, exact text, URL; a paraphrase is never stored as a quote (SPEC.md data rules). Polls are stored with pollster, dates, sample, question wording and link.
- **Review:** judgment calls go through Craig's blind queue (name and party hidden), each call public and disputable, a second reviewer once volunteers exist (promises, Dec 6; reused for the anti-democracy list, votes plan choice 11).
- **Visitor tally:** ratings never leave the phone; a shared visitor tally comes later, opt-in.
- **Votes plan (Dec 7):** swipe bills from the 115th Congress on, current and previous Congress first; a funder is a lobbying client whose PAC backed the member or spent for them or against their strongest opponent.
- **Hard line:** never tune verdicts toward far-right authoritarian ends.

## What I checked (Dec 7, on each publisher's own pages)

- **Lobbying filings never say for or against** (votes plan). So "Who got their way?" needs a funder's position from somewhere else as well as a poll. Polls alone light up nothing.
- **Funders do publish positions themselves.** Groups send Congress signed "key vote" letters naming a bill and saying support or oppose; the U.S. Chamber of Commerce keeps every one on its "Letters to Congress" page. These are the funder's own words with a date and a link, which fits "a position counts only when the disclosure states it".
- **MapLight's bill-positions dataset has ended.** It covers 2007 to 2021 (225,000 positions on 14,000 bills), is no longer updated, and is offered for research use for a licensing fee.
- **The Cooperative Election Study (CES) asks about real roll calls.** Each year its 50,000-plus respondents are asked "If you were in Congress would you have voted FOR or AGAINST each of the following?" on a handful of actual votes (2018: Gorsuch, Kavanaugh, two sanctions bills). Responses are public on Harvard Dataverse through CES 2025, each respondent with state and district. The items include nominations, so only the bill items can match a swipe card.
- **Candidate questionnaires are thin and mostly closed.** Vote Smart's Political Courage Test data is free through its API, but answers are by issue, not bill, and many candidates skip it. Ballotpedia's Candidate Connection answers are sold as a paid data product.
- **AAPOR's Transparency Initiative** lists pollsters that agree to publish their methods, wording and sample, which gives a published bar for "which polls count".

## Choices

All decided by Craig on Dec 7, one at a time, with what was not chosen.

1. **Decided Dec 7 (Craig picked "Yes, from funders' own letters" on the card): funder positions join this plan.** A funder's position on a bill comes from its own published words: signed key-vote letters and letters to Congress, and testimony, each saved with date, exact text and link. An AI finds them and proposes the bill and side; Craig reviews each in the blind queue; each call is public and disputable. This gives "Who got their way?", the verdict's voters vs funders line and the "sided with funders" reason their funder side. Not chosen: its own step later; licensing MapLight's archive (ends 2021). Scope addition was mine.
2. **Decided Dec 7 (Craig picked "Every FEC filer" on the card): which challengers.** Every candidate who has filed with the FEC for the seat, primary and general, even with nothing raised. The list comes from the FEC candidate master the pipeline already reads. Challengers are listed by money raised, most first, with "$0 raised" shown as a dash per the empty-state rule (my call, so a long field stays readable). A candidate who has withdrawn or lost the primary drops off once the FEC or the official result shows it. Not chosen: money raisers, then the ballot (my pick); general-election nominees only.
3. **Decided Dec 7 (Craig: "A for now, we can mock up a C option in the future work"): where challenger stances come from.** The candidate's own public words: campaign site, press releases, debates, social posts. An AI finds them; each is stored as filed (person, source, date, exact text, URL) with a saved copy and its SHA-256 in R2 plus an Internet Archive link, so the proof survives a deleted page. Not chosen: third-party questionnaires only (Vote Smart answers by issue; Ballotpedia's are paid). Future work: a survey we send every candidate on the swipe bills (my invention), to be mocked up later.
4. **Decided Dec 7 (Craig picked "Names the bill or takes a side on what it does" on the card): when a statement, poll question or funder letter counts for a bill.** When it names the bill (number or exact title) or takes a clear side on what the bill does. An AI proposes each match with its reasoning; Craig reviews blind; each shows "named the bill" or "on what the bill does", is public and disputable. Issue-level stances ("I'll fight big pharma") never count. Promises keep their own stricter rule (Dec 6). Not chosen: named bill only; issue-level stances.
5. **Decided Dec 7 (Craig: "We should count the updated stance then as a candidate, and perhaps note how the stance shifted. If in primary they said money out of politics but then into general said 'nvm about that' we should call it out that they flip flopped after the secured the nom. It's kind of a betrayal to primary voters"): changed statements.** The newest statement counts. Older ones stay listed under it, marked "changed", with both dates, so the shift is on the record. When the change comes after the candidate won the primary (the official result date), the row is called out as "Changed after winning the primary", with the primary-season statement and the general-season one side by side. The label wording is mine and states only the dates and both quotes. Not chosen: showing "mixed" and counting neither; the first statement counting.
6. **Decided Dec 7 (Craig picked "CES plus pollsters in AAPOR's Transparency Initiative" on the card): which polls count.** CES items that ask about a real roll call, plus polls from AAPOR Transparency Initiative members that publish full question wording, field dates and sample. Each counted poll is listed in a poll registry seed with its pollster, dates, sample size, population and a saved copy of its release. Not chosen: Transparency Initiative members only; any poll that publishes wording, dates and sample.
7. **Decided Dec 7 (Craig picked "Every counted poll shows a majority" on the card): when voters' side is clear.** Voters' side on a bill is clear only when every counted poll fielded between the bill's introduction and its vote shows a majority of all respondents, unsure included, on the same side. One counted poll is enough if it is the only one. Otherwise the bill shows "Voters split" or "No poll found" and leaves the voters vs funders tally (my labels). Not chosen: the average of counted polls over 50% among those with an opinion; the latest poll's larger side.
8. **Decided Dec 7 (Craig asked "Is there a way to somehow include all 3?", then picked "Show all three, nationwide decides" on the card): whose voters.** Each bill shows three voters lines. Nationwide is solid and is the only line that feeds the tally, so every member is judged against the same voters. The member's state is solid, shown and not counted, where CES has at least 400 respondents in that state (the 400 is my number). The district is a modeled estimate, drawn dotted, shown and not counted. Not chosen: the most local reliable line decides; nationwide only.
9. **Decided Dec 7 (Craig picked "Polls only" on the card): visitor reactions.** The verdict's voters vs funders tally uses polls only. Visitor reactions show on the Decided tab, labeled "Visitors here" apart from polls, once the opt-in visitor tally from the architecture plan exists; they never feed the tally. Not chosen: both counting, as two lines; building the opt-in visitor tally in this step.
10. **Decided Dec 7 (Craig picked "Polls and funder letters right after votes" on the card): build order.** Polls and funder positions are their own step right after votes, since they finish the verdict's voters vs funders line. Challenger stances join step 5 with promises, since both use the saved-statement table, the stance finder and the blind review queue. The order becomes: new Congress > votes > polls and funders > 4 live layer > 5 promises, challengers and forecasts. Not chosen: all of it after step 4; all of it as one step right after votes.
11. **Decided Dec 7 (Craig picked "The verdict's voters vs funders line, a hidden page, and the review queue" on the card): what ships.** The polls and funders step fills in the voters vs funders line on the hidden `/receipts/verdict` page, adds a hidden `/receipts/voters-and-funders` page listing each bill's polls, voters lines and funder letters, and ships the blind review queue. The challenger ledger page ships with step 5. Not chosen: the verdict line and the review queue only; data files and the review queue only.

## Global Constraints

- Everything earlier steps require still holds: integer cents, `null` never `0`, a source ID on every row, create-once publishing, pinned files feed the dataset and APIs only audit.
- A statement row keeps person, source, date, exact text, URL, a saved copy's SHA-256 and an archive link. A poll row keeps pollster, field dates, population, sample size, exact question wording, response shares and link.
- No URL is guessed (AGENTS.md).
- Every match of a statement, poll or funder position to a bill shows the rule or the reasoning behind it, and is disputable.
- Pipeline PRs dry-run Pipeline (nightly) on the branch with real data before Craig is asked to merge (Dec 7).
- One change per commit; docs move with the code; US spelling; no em-dashes.

## Review Focus

1. **A poll counted that the rule doesn't allow.** Only CES roll-call items and polls from pollsters on the Transparency Initiative list as of the poll's field dates count. Pinned in Task 3.
2. **Voters' side called on thin or mixed polls.** Every counted poll between introduction and vote must show a majority of all respondents, unsure included, on one side. Pinned in Task 4.
3. **A state line on too few people.** Under 400 CES respondents in the state, no state line. Pinned in Task 4.
4. **An unreviewed match published.** A letter, poll or statement that Craig hasn't approved never reaches a screen file. Pinned in Task 1.
5. **A reviewer who can see the name.** The review queue never shows a member's or candidate's name or party, or a funder's party lean, before the call is made. Pinned in Task 1.
6. **A funder with two positions.** A newer letter replaces an older one on the same bill; both stay listed. Pinned in Task 5.

---

# The tasks

## File structure after Part 1

| Path | Responsibility |
| --- | --- |
| `rules/seeds/review_decisions.csv` | every review call: item, proposed match, decision, reason, date |
| `site/src/pages/receipts/review.astro` | the blind review queue (hidden) |
| `pipeline/polls/fetch_ces.py` | CES files from Dataverse, saved raw |
| `rules/seeds/ces_roll_call_items.csv` | which CES question asks about which roll call |
| `rules/seeds/aapor_ti_members.csv` | Transparency Initiative members, with the date each list was read |
| `rules/seeds/polls.csv` | other counted polls: pollster, dates, population, sample, wording, shares, link, saved copy |
| `pipeline/finders/` | the AI finders for letters, polls and (Part 2) statements; they write proposals only |
| `rules/models/polls/voters_side.sql` | the voters' side rule (choice 7) and the three lines (choice 8) |
| `rules/seeds/funder_letters.csv` | approved funder positions with their letters |
| `rules/models/verdict/voters_vs_funders.sql` | per bill and per member, who got their way |
| `site/src/pages/receipts/voters-and-funders.astro` | the sources page (choice 11) |

# Part 1: polls and funder positions (own step, after votes)

### Task 1: The blind review queue

**Files:** `rules/seeds/review_decisions.csv` (`item_id`, `item_kind`, `proposed_bill_key`, `proposed_side`, `match_type` (`named_the_bill` or `on_what_it_does`), `decision` (`approved`, `rejected`), `reason`, `decided_on`), `pipeline/dbt/models/screens/review_queue.sql`, `review.astro`, tests.

**Interfaces:** the queue file lists every proposal without a decision: the exact text, its source and date, the bill's title and summary, and the AI's reasoning, with every person's name, party and state replaced by "[the speaker]", and a funder's name kept (funders have no party). Each call is recorded as a row in the decisions seed by pull request; the page offers a "Copy row" button that copies the row to paste. Approved rows publish with their reason; rejected rows stay in the seed and never publish. The votes plan's anti-democracy list and "What's in it" lines use this same queue. (The page, the redaction wording and the copy-row flow are my design.)

- [ ] **Step 1: Failing tests:** a proposal with a member's name shows "[the speaker]"; an approved row publishes with its reason; an item with no decision never reaches a screen file; a rejected row stays out.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Add the blind review queue`.

### Task 2: CES roll-call items (choices 6, 8)

**Files:** `pipeline/polls/fetch_ces.py`, the registry entry, `rules/seeds/ces_roll_call_items.csv` (`ces_year`, `variable`, `question_text`, `congress`, `chamber`, `roll_number`, `bill_key`), `stg_ces__responses.sql`, tests.

**Interfaces:** each CES common content file from 2016 on (the window starts with the 115th Congress) is fetched once from Harvard Dataverse and saved raw. Before the first fetch, the task reads Dataverse's terms for the files and records them in the registry; if they bar republishing figures, it stops and tells Craig. Each year's roll-call questions are mapped to their roll call from the CES guide's own wording, and each mapping goes through the review queue. Nominations and resolutions with no swipe card stay mapped but unused. Staging keeps each respondent's weight, state, district and answer.

- [ ] **Step 1: Failing tests:** a fixture year's item maps to its roll call; a nomination item maps and is flagged not-a-bill; shares use the survey's own weights.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Take file addresses from the Dataverse pages; build.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS.
- [ ] **Step 5: Commit.** `Load CES roll-call items`.

### Task 3: Other counted polls (choices 4, 6)

**Files:** `rules/seeds/aapor_ti_members.csv` (`pollster`, `listed_on`, `source_url`), `rules/seeds/polls.csv` (`poll_id`, `pollster`, `field_start`, `field_end`, `population`, `sample_size`, `question_text`, `shares` per answer, `url`, `saved_sha256`, `archive_url`), `pipeline/finders/polls.py`, tests.

**Interfaces:** the member list is read from AAPOR's own page and dated. For each bill on the swipe list, the finder searches Transparency Initiative members' own release pages for questions that name the bill or take a side on what it does, saves each release raw, and proposes the match to the review queue. Only approved polls join `polls`. A poll fielded outside the bill's introduction-to-vote window is kept and shown, never counted.

- [ ] **Step 1: Failing tests:** a poll from a pollster not on the list as of its field dates doesn't count; an issue-level question is never proposed as a match; a poll outside the window is shown and not counted.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Add the poll registry and poll finder`.

### Task 4: Voters' side (choices 7, 8)

**Files:** `rules/models/polls/voters_side.sql`, `rules/README.md`, tests.

**Interfaces:** per bill: `nationwide_side` (`for`, `against`, `split`, `none`), the counted polls behind it, and each poll's share of all respondents on each side. `state_lines` per state with at least 400 CES respondents on that item: share and respondent count, shown and never counted. Unsure and skipped answers stay in the base. Labels: "Voters split" and "No poll found". The rule's plain-words description shows on the sources page.

- [ ] **Step 1: Failing tests:** 52% and 48% For gives `split`; 55% For with 8% unsure gives `for`; one counted poll with a majority is enough; 399 respondents in a state gives no state line.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Publish the voters' side rule`.

### Task 5: Funder positions (choices 1, 4)

**Files:** `pipeline/finders/funder_letters.py`, `rules/seeds/funder_letters.csv` (`letter_id`, `funder_name`, `committee_id`, `bill_key`, `side`, `letter_date`, `exact_text`, `url`, `saved_sha256`, `archive_url`, `match_type`), `published/funder_positions.sql`, tests.

**Interfaces:** for each funder that lobbied on a swipe bill (the votes plan's `bill_lobbying`), the finder searches the funder's own site and its letters to Congress (key-vote letters, coalition letters it signed, testimony) for the bill, saves each page raw, and proposes bill and side to the review queue. A coalition letter counts for each named signer. The newest approved letter on a bill is that funder's position; older ones stay listed, marked "changed". A funder with no letter shows "No stated position" and is left out of the tally.

- [ ] **Step 1: Failing tests:** an approved support letter gives `for`; a newer oppose letter replaces it and both stay listed; an unapproved letter doesn't publish; a letter only on the issue isn't proposed.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS; record how many swipe bills have at least one funder position.
- [ ] **Step 5: Commit.** `Add funder positions from their own letters`.

### Task 6: Who got their way (choices 7, 9)

**Files:** `rules/models/verdict/voters_vs_funders.sql`, `rules/README.md`, tests.

**Interfaces:** per bill, "Who got their way?" where nationwide voters' side and the funders' side are opposite: the funders' side is clear when every funder with a stated position on the bill agrees, else "Funders split" (my rule). Per member per bill, the member's own funders (votes plan choice 8) with stated positions, against nationwide voters; when they are opposite, the member's vote counts for one side. The verdict line reads "When voters and funders disagreed: Funders X, Voters Y" with the number of bills it rests on. Polls only; visitor reactions never count.

- [ ] **Step 1: Failing tests:** a member voting with funders against voters adds to Funders; split funders leave the bill out; a bill with no clear voters' side is out; the bill count matches.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Publish who got their way`.

### Task 7: Screen files

**Files:** `bill_screens.sql`, `verdict_screen.sql`, member screen, generated TypeScript, tests.

**Interfaces:** `bill/1` gains `voters` (nationwide side and its polls with exact wording, state lines) and `funders` (each stated position with its letter link). `verdict/1` and each member's file gain the voters vs funders counts and the bills behind them.

- [ ] **Step 1: Failing tests:** a bill's file shows each poll's exact wording; a member with no qualifying bills shows `null` and "No bills qualify yet".
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS.
- [ ] **Step 5: Commit.** `Add voters and funders to bill, verdict and member files`.

### Task 8: Hidden pages (choice 11)

`/receipts/verdict` gains the voters vs funders line, which taps to its bills. New `/receipts/voters-and-funders` (`noindex`, footer preview group): each swipe bill's nationwide line, state lines, district line as "coming later", every poll with its wording, and every funder letter, each with its source link and review reason. `/receipts/review` joins the preview group.

**Done when:** Craig opens a bill on his phone and can trace "Who got their way?" to each poll and letter.

### Task 9: Docs

README status, ARCHITECTURE.md (polls, letters and the finders in the pipeline), SPEC.md (voters vs funders sources; "Voters split", "No poll found", "Funders split"), the data sources page (CES with its terms and citation, AAPOR list date, each funder letter's source). One commit with the last code task.

# Part 2: challenger stances (in step 5, with promises)

Part 2's tasks go into the step 5 plan, which shares the statements table and the finder with promises. What they must do:

### Task 10: Statements table

`published/statements.sql` (`statement_id`, `person_id` (candidate ID), `source_kind` (`campaign_site`, `press_release`, `debate`, `social`), `said_on`, `exact_text`, `url`, `saved_sha256`, `archive_url`), shared by promises and challenger stances. Each page is saved raw in R2 and sent to the Internet Archive when found (choice 3).

### Task 11: Challenger roster (choice 2)

Every FEC filer for each seat in the current cycle, primary and general, from the candidate master, ordered by money raised, $0 shown as a dash; dropped once the FEC or the official result shows a withdrawal or a primary loss.

### Task 12: Stance finder and changed stances (choices 3, 4, 5)

The finder searches each candidate's own sites and posts for statements on the swipe bills and proposes matches to the review queue. The newest approved statement counts; older ones show "changed" with both dates; a change dated after the candidate's primary win shows "Changed after winning the primary" with both quotes side by side.

### Task 13: Challenger ledger page

Hidden `/receipts/race?seat=`: the incumbent's votes beside each challenger's stated positions, bill by bill, dashed, "No stance found" where none, and a count match ("3 of 4 stated positions match you").

## Future work

- **District voter estimates** (choice 8): a published model from CES responses, drawn dotted, with its method and error shown. Built after the nationwide and state lines ship.
- **Our own candidate survey** (choice 3, Craig: mock it up later). Every candidate gets the swipe bills to answer For or Against; answers show dashed, sourced to the survey.

## Open risks

- **Few bills qualify.** A bill needs a poll and a funder's stated position on opposite sides. Most will have neither; the tally says how many bills it rests on.
- **Poll wording leans.** Two polls on one bill can disagree because of wording; the exact wording always shows beside the figure.
- **Campaign sites change and vanish.** Only the saved copy and the archive link prove what was said.
