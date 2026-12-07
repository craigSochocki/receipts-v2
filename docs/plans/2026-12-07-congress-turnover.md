# Congress Turnover Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The funding story shows Congress turning over, House and Senate, from the outgoing 119th to the incoming 120th (sworn in January 3, 2027): who holds every seat in each, by party, and how many members of each Congress are "clean" by Craig's definition. Winners come from Call the Map until the 120th is sworn in. This step sits between step 3 (screen files and snapshots, done) and step 4 (live layer); Craig decided Dec 6 that it is its own step.

**Architecture:** Three new inputs join the nightly fetch: Call the Map's results file, the congress-legislators roster, and FEC's itemized independent expenditures. Older FEC cycles join by a monthly fetch for the career and current-term marks. Senate money joins House money by making the money tables office-agnostic, as ARCHITECTURE.md's shared model asks. dbt builds a `seats` table, one row per seat per Congress, and a `clean_marks` table, two marks per member per Congress (Clean and Career Clean), from published SQL rules. The matcher that already joins ballot names to FEC candidates runs as a dbt Python model. The story file moves to `story/2`, carrying both Congresses seat by seat. One hidden proof page draws the two chambers side by side, linked from a footer preview group until launch.

**Tech Stack:** as step 3. Python fetches and holds per-item logic (the matcher, display names); dbt on DuckDB does the set logic; constants live in CSV seeds read by both; dataclasses are the schema. No new dependency.

**Spec:** [ARCHITECTURE.md](../../ARCHITECTURE.md), [SPEC.md](../../SPEC.md) (funding story steps 1 to 3, money ladder), [MATCHER.md](../../MATCHER.md), the [step 3 plan](2026-12-06-screen-files-and-snapshots.md) (choice 7 and "After this plan").

## Decided before this plan

- Seats are stored per Congress (Craig, Dec 6).
- The step covers the House and the Senate (Craig, Dec 7).
- Winners come from Call the Map's results data (Craig, Dec 7). It is free under CC BY 4.0, credited to Call the Map with a link to callthemap.com/results, and to "civicAPI (civicapi.org), compiled from state and county election offices" for rows whose source is civicAPI.
- A clean candidate takes "No corporate PAC money, including AIPAC and UDP" (Craig's words, Dec 6). Outside spending for a candidate counts against clean, and so does outside spending against their opponent (Craig, Dec 6).
- Whether many more clean candidates won is Craig's belief, not a fact. The plan builds the counts and lets the data say; no figure is expected in advance.

## What I checked (Dec 7, from the pins in this repo and Call the Map's data page)

- **Call the Map's races file has every seat.** The Dec 4 pin (`data/results/2026/general/races.csv`) holds 435 House races and 35 Senate races. 35 is the 33 regular Senate seats plus two specials, Florida and Ohio. Nothing marks a special: both are titled plainly "Florida Senate" and "Ohio Senate", and race IDs (`SEN-FL`) allow one Senate race per state.
- **Status already says certified.** Call the Map's dictionary: `counting` is uncalled, `called` is Call the Map's call, `final` means the state certified. A `manifest.json` lists every file with its SHA-256, and each download's ETag is its checksum. No update schedule is stated.
- **Three House seats had no winner on Dec 4.** LA-05 and LA-06 go to a runoff on December 12. MN-01 is in recount and the file shows it counting; `pipeline/results/calls.py` already carries Craig's hand call for Jake Johnson until the file catches up (certification is set for December 8).
- **Senate money is already in the 2026 bulk files.** The candidate master holds senators not up until 2030 (Sanders, `S4VT00033`, election year 2030), and the linkage file links their committees with FEC election year 2026. The House-only linkage model filters on the candidate's election year, which would drop them; the Senate needs the FEC election year instead.
- **Outside spending is pinned already.** `data/fec/2026/ie/` holds FEC's itemized independent expenditures: 51,913 rows (34,607 House, 17,125 Senate), each marked support or oppose and primary or general. The older exporters read it today through `fec.expenditure_reader`; the nightly pipeline doesn't fetch it yet.
- **Much of the logic exists in the older exporters.** `pipeline/results/` reads Call the Map, applies hand calls and matches ballot names to FEC candidates (1,224 of 1,808 federal ballot rows matched on Dec 4, with overrides). `fec.candidate_money` holds Craig's AIPAC, UDP and corporate PAC rules, and `results.benefit` credits spending against a target to their strongest opponent. This plan moves those rules into the nightly pipeline rather than writing them again.
- **SPEC.md already uses the word "clean".** The money ladder's rung 4 is "Clean: committee-money activity and none of the three tracked kinds", and principle 7 says money below a threshold is never "clean". Craig's definition is close to rung 4 but counts outside spending more widely (choice 4).

## Open choices

Craig settled all 13 on Dec 7, one at a time in the channel; each is marked **Decided** with his words. Where his answer added to the lean, the addition is spelled out and the tasks follow it.

1. **Decided Dec 7 (Craig: "Congress-legislators"): where the outgoing 119th comes from.** The @unitedstates congress-legislators dataset (README.md already names it the crosswalk seed), fetched nightly and frozen as the 119th from the last copy before January 3. It carries Bioguide IDs, FEC candidate IDs, party, state, district and Senate class, so members join to their money without matching names. A seat vacant at the end shows as vacant. Tasks 2, 7.
2. **Decided Dec 7 (Craig: "Switch on Jan 3"): what the 120th shows before and after January 3.** Before, Call the Map's winners, each marked "called" or "certified" from its status. From January 3, the sworn roster from congress-legislators replaces them, and Call the Map stays only for votes and margins. A seat with no winner yet (the Louisiana runoffs until Dec 12) shows "not decided" with Call the Map's reason. Tasks 7, 12.
3. **Decided Dec 7 (Craig: "We can consider currently clean using current term but also want to consider career clean"): two marks, not one.**
   - **Clean** (the current-term mark) judges the money of the member's current term: two years for the House, up to six for a senator (a class 2 senator in the 119th, 2021 to 2026; class 3, 2023 to 2026; class 1, 2025 to 2026).
   - A member of the 120th whose new term hasn't started is judged on the campaign that won the seat: 2025-26 for the House and for the Florida and Ohio specials, and the six years since the seat was last up, 2021 to 2026, for a class 2 senator. This reading is mine, not Craig's words; it keeps a newcomer from showing clean only because their term hasn't begun.
   - **Career Clean** judges all of a member's FEC history, every candidate ID the crosswalk gives them, back to the earliest bulk files.
   - The page labels them "Clean" and "Career Clean" (Craig, Dec 7); in the data they are `mark_kind` `current` and `career`.
   - Either mark is left blank, never "clean", for a member with no money activity in its window.
   - The older cycles come from FEC's small committee files (committee master, candidate master, linkages and pas2, which also carries outside spending as 24E and 24A rows), which go back decades. AIPAC's PAC and UDP were founded in 2021, so earmarks through AIPAC need the large individual-gift files only for 2022 and 2024, beside 2026, which the pipeline already fetches. FEC's itemized independent expenditure file covers recent cycles only; before it, pas2 is the record. Tasks 4a, 8.
4. **Decided Dec 7 (Craig: "Leave party out"): which outside spending breaks clean.** Independent expenditures for the member, or against their opponent, by anyone except party committees (the DCCC, NRCC, DSCC, NRSC and state and national parties, FEC committee types X and Y, listed in a seed). Party spending still shows on the ledger; it just doesn't break clean. Electioneering communications and communication costs don't count, because they don't name support or oppose. Task 8.
5. **Decided Dec 7 (Craig: "Strongest opponent"): spending against an opponent.** As `results.benefit` already does it (Craig, Dec 4 and 5): credited only to the target's strongest opponent, the one with the most votes, in the election the spender filed it under. The general election counts everywhere; a primary counts only where its results are loaded (today, Michigan), and the story says so. Task 8.
6. **Decided Dec 7 (Craig: "Refunds excuse it"): thresholds and refunds.** Any dollar kept breaks clean, and the amount is always shown. A gift the candidate's committee refunded in full, with the refund on file, is excused; a partial refund leaves the kept part, which still breaks clean. Both the gift and the refund show on the ledger. Pledged candidates are still mailed corporate PAC checks and send them back; without this rule they would lose clean for a gift they refused. SPEC.md's ladder takes this definition in the same commit, so "clean" means one thing everywhere. Task 8.
7. **Decided Dec 7 (Craig: "Earmarks count"): AIPAC earmarks.** AIPAC counts its own gifts plus individual gifts earmarked through AIPAC, as `fec.candidate_money` does today (Craig, Dec 3). Task 8.
8. **Decided Dec 7 (Craig: "As filed, caucus noted"): independents.** Shown with the party as filed (Independent), with who they caucus with noted where congress-legislators records it. Task 9.
9. **Decided Dec 7 (Craig: "One table"): Senate money's shape.** The `house_*` tables become office-agnostic (`candidates`, `committees`, `contributions`, `candidate_totals`, `candidate_bloc_money`) with an `office` column, as ARCHITECTURE.md's shared model says. Screen paths don't change, since member files are keyed by candidate ID. Tasks 3, 4.
10. **Decided Dec 7 (Craig: "From term dates"): specials and the seat they fill.** No hand list. A senator whose term ends before January 3, 2027 leaves their seat to that state's 2026 race winner; everyone else carries over. A check blocks the publish unless every state has exactly two senators in each Congress. A special's winner sworn in before January 3 appears in the 120th only. Task 7.
11. **Decided Dec 7 (Craig: "Leave them out"): delegates.** The six non-voting delegates are left out, so the House counts 435, as SPEC.md says. They come later with a label. Task 7.
12. **Decided Dec 7 (Craig: "Hidden page first but link the hidden pages in the footer so i can preview them until we launch publicly"): what ships.** One hidden proof page, `/receipts/congress`, `noindex`, drawing both chambers for each Congress with party shading and both clean marks, in the locked look. The site footer gains a preview section linking the hidden pages (this one and step 3's member page) until public launch; they stay `noindex`. This replaces step 3's "unlinked" for the member page. The funding story page waits for its own step. Tasks 11, 13.
13. **Decided Dec 7 (Craig: "Mark it"): a winner the matcher can't place.** A mark, not a block. The seat shows its winner by ballot name with "money not matched yet" and dashes, never $0.00, and the nightly log lists it for an override PR. A wrong count of seats does block (choice 10). Task 6.

## Setup only Craig can do

None. Call the Map, congress-legislators and FEC's bulk files are public downloads, and the nightly workflow already has the R2 secrets.

## Global Constraints

- Everything step 3's constraints say still holds: integer cents, `null` never `0` for a missing figure, `source_id` on every filed row, `schema` and `figures` on every screen file, create-once publishing.
- Rows from Call the Map keep `race_id`, `source` and `source_url`; rows from congress-legislators keep the Bioguide ID; independent expenditure rows keep `file_num`, `tran_id` and `image_num`.
- Counts from Call the Map are unofficial until a state certifies. Every seat filled from it carries its status, and the screens say "called" or "certified".
- The credit for Call the Map (and civicAPI where it supplied a row) appears wherever its data does: the story file carries it, and the proof page and the data sources page print it.
- No URL is guessed (AGENTS.md). Each new source's address is taken from its publisher's own page or manifest in the task that adds it, and written into its registry entry with where it came from.
- Craig's rule (Dec 7): before Craig is asked to merge any PR that touches the pipeline, Pipeline (nightly) runs as a dry run on the PR branch with real data, and the ask comes only when it's green.
- One change per commit; docs move with the code; US spelling; no em-dashes.

## Review Focus

1. **A state with the wrong number of senators.** Florida with three (the appointee kept alongside the special's winner) or Ohio with one. Blocks the publish. Pinned in Task 7.
2. **A seat with no winner yet.** LA-05 before December 12: the seat appears, "not decided", with the runoff named, and counts toward no party. Pinned in Task 7.
3. **A member with zero money.** No clean mark and no dollar figures, only dashes. Pinned in Task 8.
4. **Spending against a candidate in a race with one candidate.** No opponent, so nobody is credited and nobody loses clean for it. Pinned in Task 8.
5. **An amended independent expenditure.** The original and its amendment count once, at the amended amount. Pinned in Task 5.
6. **A refunded corporate PAC check.** A pledged candidate who sent the check back stays clean, and the ledger shows both rows. A refund that covers only part of the gift doesn't excuse it. Pinned in Task 8.

---

# The tasks

## File structure after this step

| Path | Responsibility |
| --- | --- |
| `pipeline/results/fetch_raw.py` or `fec/fetch_raw.py` | Call the Map and congress-legislators join the nightly raw fetch, with checksums |
| `pipeline/dbt/models/staging/stg_callthemap__races.sql` | Call the Map races, typed |
| `pipeline/dbt/models/staging/stg_legislators__terms.sql` | one row per member term, with Bioguide and FEC IDs |
| `pipeline/dbt/models/staging/stg_fec__independent_expenditures.sql` | itemized IEs, latest amendment only |
| `pipeline/dbt/models/published/candidates.sql` (and siblings) | the `house_*` tables, office-agnostic |
| `pipeline/dbt/models/intermediate/int_result_matches.py` | the matcher, as a dbt Python model |
| `pipeline/dbt/models/published/race_results.sql` | each ballot row with its FEC candidate ID where matched |
| `pipeline/dbt/models/published/seats.sql` | one row per seat per Congress |
| `rules/models/clean/clean_marks.sql` | Craig's clean rule, public, beside the bloc rules |
| `rules/seeds/party_committee_types.csv` | FEC committee types counted as party committees, whose spending doesn't break clean (choice 4) |
| `pipeline/dbt/models/screens/story_screen.sql` | `story/2` |
| `site/src/pages/receipts/congress.astro` | the hidden proof page |

### Task 1: Fetch Call the Map's results nightly

**Files:** `pipeline/results/files.py`, the raw fetch, `.github/workflows/pipeline-nightly.yml`, `pipeline/tests/test_fetch_raw.py`.

**Interfaces:** `results/races.csv` and `results/manifest.json` land in the raw folder and in R2 under `raw/` like the FEC files, listed in the night's manifest. The fetch compares the download's SHA-256 with the publisher's manifest; a mismatch fails the run before dbt starts.

- [ ] **Step 1: Failing tests:** a fixture manifest whose checksum matches passes; one that doesn't raises with both checksums named.
- [ ] **Step 2:** Run `pytest pipeline/tests/test_fetch_raw.py -q`. Expected: FAIL.
- [ ] **Step 3:** Add the manifest address from Call the Map's data page; fetch both files; compare.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Fetch Call the Map's results nightly, checked against its manifest`.

### Task 2: Fetch the congress-legislators roster (choice 1)

**Files:** a `legislators` registry entry, the raw fetch, `stg_legislators__terms.sql`, `pipeline/tests/test_dbt_legislators.py`.

**Interfaces:** `stg_legislators__terms`: `bioguide_id`, `fec_candidate_ids` (list), `full_name`, `chamber`, `state`, `district` (House), `senate_class`, `party`, `caucus`, `term_start`, `term_end`. The 119th is the frozen copy (choice 1); before January 3 the frozen copy is the latest night's.

- [ ] **Step 1: Failing tests:** a fixture with a House member, a senator of each class, an appointee whose term ends in November 2026, and an independent who caucuses with Democrats.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Confirm the file address and license from the dataset's own README; add the fetch and the staging model.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Fetch the congress-legislators roster nightly`.

### Task 3: Office-agnostic money tables (choice 9)

**Files:** rename `published/house_*.sql` and `int_house_linkages.sql`; `pipeline/model/published.py`; `_contracts.yml` (regenerated); screen models; tests.

**Interfaces:** the same tables without `house_` and with `office` (`H` or `S`). No figure changes: a test compares every House row before and after.

- [ ] **Step 1:** Write the before-and-after test over the fixture build.
- [ ] **Step 2:** Rename; regenerate contracts and TypeScript types.
- [ ] **Step 3:** Run `pytest -m "not local_pin"` and the site tests. Expected: PASS, House figures unchanged.
- [ ] **Step 4: Commit.** `Make the money tables office-agnostic`.

### Task 4: Senate money

**Files:** `int_linkages.sql`, the totals check, member screen, tests.

**Interfaces:** Senate candidates join through linkages whose FEC election year is the cycle (not the candidate's election year), so senators not up in 2026 keep their 2025-26 money. The blocking check (published gifts against the raw file) and the "behind" marks cover Senate committees too.

- [ ] **Step 1: Failing tests:** a fixture senator with election year 2030 and a committee filing in 2026 appears with their gifts; the blocking check catches a dropped Senate row.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Widen the linkage filter by office; add Senate summaries to the marks.
- [ ] **Step 4:** Run, then the nightly dry run on the branch. Expected: PASS; Senate member files appear.
- [ ] **Step 5: Commit.** `Add Senate money to the nightly pipeline`.

### Task 4a: Older cycles for the clean marks (choice 3)

**Files:** the raw fetch (a cycle list per file key), `stg_fec__*` models read every fetched cycle with a `cycle` column, tests.

**Interfaces:** committee master, candidate master, linkages and pas2 for every cycle FEC publishes, back to the earliest; individual contributions for 2022 and 2024 beside 2026 (AIPAC earmarks only need cycles since its PAC was founded in 2021). Closed cycles change rarely, so they are fetched by their own monthly workflow, stored in R2 with checksums like the nightly files, and read by the nightly build from there; only 2026 is fetched every night. Every row keeps its cycle and source ID.

- [ ] **Step 1: Failing tests:** a fixture with two cycles stages both, each row carrying its cycle; a 24E row in an old pas2 file reaches `outside_spending` with its source ID.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Take each cycle's file addresses from FEC's bulk data page; add the monthly fetch and the cycle column.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS; record the older files' sizes and the build's time and memory.
- [ ] **Step 5: Commit.** `Fetch older FEC cycles for career and current-term marks`.

### Task 5: Independent expenditures

**Files:** add `ie` to the nightly fetch; `stg_fec__independent_expenditures.sql`; `published/outside_spending.sql`; tests.

**Interfaces:** `outside_spending`: `cycle`, `spender_committee_id`, `spender_is_party` (committee type X or Y), `candidate_id`, `stance` (`support`, `oppose`), `election` (`primary`, `general`, other kinds kept as filed), `amount_cents`, `expenditure_date`, `file_number`, `transaction_id`, `image_number`. An amended row replaces the row it amends (by filer and transaction ID, latest filing wins). A non-blocking mark compares each spender's totals with pas2's 24E and 24A rows. Cycles before the itemized file exists come from pas2's 24E and 24A rows (Task 4a).

- [ ] **Step 1: Failing tests:** an original and its amendment count once at the amended amount; a row with no candidate ID is kept out and counted in the log.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build the models.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Stage FEC's itemized independent expenditures`.

### Task 6: Match results to candidates (choice 13)

**Files:** `int_result_matches.py` (calls `results.matcher` and `results.match_overrides`), `published/race_results.sql`, tests.

**Interfaces:** `race_results`: `race_id`, `chamber`, `state`, `district`, `ballot_name`, `party`, `votes`, `share_pct`, `outcome`, `status`, `reason`, `called_utc`, `candidate_id` (null when unmatched), `match_route`, `source`, `source_url`. Hand calls in `results/calls.py` apply until Call the Map's file catches up. An unmatched winner is listed in the run log.

- [ ] **Step 1: Failing tests:** the matcher's existing cases run through dbt and give the same matches as `exporters.results`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build the model.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Match Call the Map's results to FEC candidates in the pipeline`.

### Task 7: Seats per Congress (choices 1, 2, 10, 11)

**Files:** `published/seats.sql`, `tests/assert_seat_counts.sql`, tests.

**Interfaces:** `seats`: `congress` (119, 120), `chamber`, `state`, `district` (House) or `senate_class`, `bioguide_id`, `candidate_id`, `name`, `party`, `caucus`, `basis` (`sworn`, `certified`, `called`, `carried_over`, `not_decided`, `vacant`), `reason`, `race_id`. The 120th's Senate is the 119th's senators whose terms run past January 3, 2027, plus each state's 2026 winner.

- [ ] **Step 1: Failing tests:** each Congress has 435 House rows and 100 Senate rows, two per state; Florida's appointee is in the 119th and the special's winner in the 120th; LA-05 is `not_decided` with its runoff; a vacant 119th seat is `vacant`.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build the model and the blocking count check.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Store seats per Congress for the 119th and 120th`.

### Task 8: Clean marks (choices 3 to 7)

**Files:** `rules/models/clean/clean_marks.sql`, `rules/seeds/party_committee_types.csv`, `rules/README.md`, SPEC.md's ladder, tests.

**Interfaces:** `clean_marks`: one row per `congress`, `candidate_id` and `mark_kind` (`current`, `career`), with the `window` it judged (such as `2021-2026` or `career`), `corporate_pac_kept_cents`, `aipac_kept_cents` (own gifts and earmarks), `refunded_cents`, `udp_for_cents`, `outside_for_cents` and `outside_against_opponents_cents` (both without party committees), `party_outside_cents` (shown, never counted), `mark` (`clean`, `not_clean`, `no_money`) and `reasons` (which kinds broke it). Corporate PAC, AIPAC and UDP use the seeds the bloc rules already read. A gift is excused when the candidate's committee filed refunds to that donor committee that add up to the gift; Step 3 confirms the refund transaction types against FEC's data dictionary before the rule reads them. Spending against an opponent is credited by `results.benefit`'s rule, moved into SQL.

- [ ] **Step 1: Failing tests:** one corporate PAC dollar kept breaks clean; the same gift refunded in full doesn't, and both rows reach the ledger; a partial refund breaks clean for the kept part; an AIPAC earmark breaks clean; a party committee's spending for the member doesn't break clean but shows; a super PAC's spending against the opponent breaks clean for the strongest opponent only; spending against the only candidate in a race credits nobody; a member with no money in a window gets `no_money`; a 2023 AIPAC gift breaks a class 3 senator's current and career marks, and a 2019 one breaks only the career mark.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the rule, its seed and its plain-words description, shown beside every mark.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Publish Craig's clean rule as a public rule`.

### Task 9: Story file, version 2 (choice 8)

**Files:** `pipeline/model/screens.py` (`StoryScreen` to `story/2`), `story_screen.sql`, generated TypeScript, tests.

**Interfaces:** `story/2` drops `seats_basis` and adds `congresses`: for 119 and 120, each chamber's seats in seating order (`seat`, `party`, `caucus`, `name`, `candidate_id`, `basis`, `money_matched`, `current_mark`, `career_mark`), with `figures` for seats by party and for clean, not clean and no money under each mark, per Congress and chamber. It carries `results_as_of` (latest `count_updated_utc`) and the credit lines.

- [ ] **Step 1: Failing tests:** both Congresses present; a seat's figures change when its party changes; the credit lines are present.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Build.
- [ ] **Step 4:** Run, then the nightly dry run. Expected: PASS.
- [ ] **Step 5: Commit.** `Carry both Congresses in the story file`.

### Task 10: Docs

README status, ARCHITECTURE.md's "what's built", the data sources page (Call the Map, civicAPI, congress-legislators, the IE file), and SPEC.md's ladder (choice 6). One commit with the last code task it describes.

### Task 11: Hidden proof page (choice 12)

**Files:** `site/src/pages/receipts/congress.astro` and an island, tests.

Two chamber pictures per Congress (House arc, Senate arc), party shading, both marks ("Clean" and "Career Clean", each with its window), a toggle between the 119th and the 120th, "called" and "certified" labels, FILED THRU and results dates, the credit line. `noindex`; linked only from the footer's preview group (Task 13).

**Done when:** Craig opens it on his phone and sees both Congresses with real seats.

### Task 12: January 3 switch (choice 2)

Before January 3, a test with a fixture roster showing 120th terms proves the seats move from `called` or `certified` to `sworn` with no code change on the day. After the first nightly run on January 3 or later, the thread checks the 120th's seats against the roster.

### Task 13: Preview links in the footer (choice 12)

**Files:** the site footer component, tests.

A "Previews" group in the footer links `/receipts/congress` and the member page for one real member; each seat on the congress page also links to its member page. The pages stay `noindex`, and the links carry `rel="nofollow"`. The group comes out at public launch, on Craig's word.

- [ ] **Step 1: Failing test:** the footer shows both preview links; both pages still carry `noindex`.
- [ ] **Step 2:** Run `cd site && npm test`. Expected: FAIL.
- [ ] **Step 3:** Add the group.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Link the preview pages from the footer until launch`.

---

## Open risks

- **The date.** The 120th is sworn in January 3, 2027. Tasks 1 to 9 must merge before then for the story file to show winners while they're news; Task 12 proves the switch beforehand.
- **Uncalled seats.** Call the Map has no stated update schedule. The Louisiana runoffs are December 12; if its file lags, those seats stay "not decided" until it catches up.
- **A special's winner sworn in early.** If Florida's or Ohio's winner is sworn in before January 3, the 119th's last copy shows them, not the appointee. Choice 10 puts them in the 120th only; the check still needs exactly two per state.
- **Outside spending duplicates.** FEC's itemized file mixes 24- and 48-hour reports with later regular filings. The amendment rule in Task 5 may not catch every repeat; the mark against pas2 shows where totals differ.
- **Unmatched winners.** The matcher left 581 ballot rows unmatched on Dec 4, mostly losing minor candidates. Any unmatched winner shows "money not matched yet" until an override lands.
- **Few members may come out clean.** That is the data's answer, not a bug. The story shows the counts as they come out.
- **Older cycles' size.** The committee files are small, but the 2022 and 2024 individual-gift files are each tens of millions of rows, like 2026's. Task 4a records time and memory; if the nightly build can't hold three cycles, the older ones are reduced once to AIPAC earmark rows and kept as Parquet.
- **Refund rows.** Refunds to a PAC are filed by the candidate's committee; the transaction types are confirmed in Task 8, not here. A refund filed in a later cycle than its gift still excuses it in the career mark, but not in a current-term window that ended first.
- **Career history needs every candidate ID.** congress-legislators lists a member's FEC IDs; one it misses leaves part of a career out. The member page lists the IDs it counted.
- **congress-legislators' license and address** are confirmed in Task 2, not here.

## After this plan

Step 4, the live layer, planned in [Live layer](2026-12-07-live-layer.md). Senate money and seats are then in the archive D1 loads from.
