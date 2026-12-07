# Live Layer Implementation Plan (step 4)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The end of the funding story becomes something a visitor can question. Filter chips light up seats; the ask box takes a typed question, has an AI write one read-only query, runs it on D1 and lights up the answer on the chamber, with the query shown and every row tapping through to its filing. A visitor who shares an answer gets a link that opens exactly what they saw, with "figures changed since" when today's data reads differently. Building starts after the Congress turnover step lands (due January 3), because D1 loads the seat, money and clean-mark tables that step makes.

**Architecture:** The trusted core stays the only writer of the record. After each nightly publish, a loader reads the snapshot's archived Parquet (step 3 choice 14) and brings D1 up to that snapshot, writing only rows that changed. A Pages Function at `/api` answers the ask box: the AI turns the question into one SQL `SELECT`, a guard checks it against an allowlist of views, D1 runs it, and the Function returns the rows, the query and the snapshot they came from. The AI never sees the rows and writes no words the visitor reads as an answer. The live layer writes only to its own bucket: Share, where the Function reruns the query itself and stores question, query, rows and date as a small create-once file, and the text of unanswered questions, deleted after 30 days (choice 12).

**Tech Stack:** as steps 3 and the Congress step, plus Cloudflare D1, Workers AI through AI Gateway, and one SQL parser in the Function (pinned with `==` when its task starts). D1 is SQLite, so the loader's tests run against Python's own `sqlite3` with no new Python dependency.

**Spec:** [ARCHITECTURE.md](../../ARCHITECTURE.md) (Three layers, Serving, Ask box, Versioning), [SPEC.md](../../SPEC.md) (Explore, States, Needs a server or AI), the [step 3 plan](2026-12-06-screen-files-and-snapshots.md) ("Prepares for step 4") and the [Congress turnover plan](2026-12-07-congress-turnover.md).

## Decided before this plan

All Craig's, Dec 6 unless dated.

- Three layers: trusted core, CDN serving, and a live layer that reads the record and never writes it.
- Designed screens are prebuilt files on the CDN. D1 and a Worker serve only the explore filters and the ask box (the filters part replaced by choice 1, Dec 7). The Parquet archive is the source of truth; D1 can be rebuilt from it at any time.
- Ask box option B: an AI writes a read-only query, the visitor sees that query, and the answer is the records it returns. An AI prose answer with citations stays an open question for later.
- Ask box and filter answers freeze on Share: query, rows and date saved as a small file, the only write the live layer makes (choice 12, Dec 7, adds unanswered questions kept 30 days in the same bucket). The link reruns the query for the "changed since" note.
- The nightly pipeline loads D1 after the checks pass. A Cloudflare cron patches roll calls hourly on vote days.
- D1 loads from each snapshot's archive (step 3 choice 14). D1's `CREATE TABLE` is generated from the published dataclasses, like the dbt contracts and TypeScript types (step 3, "Prepares for step 4").
- Hidden pages are linked from the footer's preview group until public launch (Congress step choice 12, Dec 7).
- Pipeline PRs dry-run Pipeline (nightly) on the branch with real FEC data before Craig is asked to merge (Dec 7).

## What I checked (Dec 7, Cloudflare's docs and this repo)

- **The free plan's D1 write limit is the tight one.** Workers Free: 500 MB per database, 5 million rows read and 100,000 rows written a day, enforced since September 1, 2026 (queries fail until midnight UTC). Workers Paid ($5 a month): 10 GB per database, 25 billion reads and 50 million writes a month included. Indexes count as extra written rows.
- **Today's tables are bigger than one free night of writes.** House committee gifts alone are 177,387 rows (step 3's real-pin run); the pinned independent expenditure file is 51,913 rows; the Congress step adds Senate money, seats, results and two marks per member. A first load is several hundred thousand rows, so on Free it takes several nights unless only small tables go in (choices 2 to 4). Individual gifts run to millions of rows for House and Senate committees and don't fit Free at all.
- **Pages Functions take every binding this needs.** D1, Workers AI and R2 bind to a Pages Function from the dashboard (Settings, Bindings), as `RECEIPTS_DATA` already does. Only one Workers AI binding per Pages project. The Workers rate-limiting binding isn't listed for Pages Functions; AI Gateway has its own rate limits and spend limits for Workers AI calls.
- **Workers AI's free allocation is 10,000 Neurons a day** on both plans, then $0.011 per 1,000 Neurons on Paid only. Since July 28, 2026 a few large models require Workers Paid; several mid-size models remain on Free. How many questions a day 10,000 Neurons covers depends on the model and the prompt's length, measured in Task 7.
- **D1 has no read-only connection.** A D1 binding can write. D1 itself only detects read-only queries (`SELECT`, `EXPLAIN`, `WITH`) for retries. So the guard in the Function is what keeps the AI's query read-only, and the binding should reach nothing worth writing to (choice 8).
- **Votes aren't in the pipeline yet.** No roll-call source is fetched today (SPEC.md's data table lists roll calls as layer 2, "designed as a later layer"), so the vote-day cron has nothing to patch yet (choice 14). Workers Free allows 5 cron triggers per account, and a cron-only Worker needs no route.
- **The site has no React yet.** Step 3's proof page builds HTML in plain TypeScript; the explore page follows the same pattern unless its island needs more (Task 11).

## Choices

All 14 were decided by Craig on Dec 7, one at a time; each is marked **Decided** with his answer and what was not chosen. The tasks are written to these answers.

1. **Decided Dec 7 (Craig: "In the browser"): where the filter chips run.** In the browser, from one prebuilt explore file: 535 seats with party, chamber, bloc and both clean marks is a few dozen KB, so chips cost no request and work offline. D1 serves only the ask box, donor search and shares. This replaces the Dec 6 call that D1 serves the filters; ARCHITECTURE.md changes with Task 12. Tasks 4, 11.
2. **Decided Dec 7 (Craig: "Add employer rollups"): what D1 holds.** The published tables except individual gifts (seats, candidates, committees, totals, bloc money, both clean marks, outside spending, race results and committee gifts to candidates), plus one new table, `employer_gifts`: individual gifts summed by candidate and employer as filed (Task 1a). The rollup was my proposal. A question about one person's gifts gets "We can't answer that from the filings yet" with a link to the member's ledger. Not chosen: everything, individual gifts included, which needs Workers Paid. Tasks 1, 1a, 2.
3. **Decided Dec 7 (Craig: "Stay free"): which Cloudflare plan.** Workers Free. D1 loads changed rows only and stops before the day's 100,000-write allowance, so the first load spreads over several nights (tables land smallest first, `employer_gifts` last, and the ask box says which are loaded). The ask box gets what 10,000 Neurons a day covers, and the Function stays under 100,000 requests a day. Not chosen: Workers Paid at $5 a month. Tasks 2, 3, 7.
4. **Decided Dec 7 (Craig: "Changed rows, whole"): how D1 loads.** Versioned rows. Each row carries the snapshot it appeared in and the one it was replaced in; the loader writes only new and changed rows and closes replaced ones, then flips that table's pointer row last. The ask box reads views that show each table's pointer snapshot, so a visitor never sees a half-loaded table, tables finished on the free plan's first nights are usable before the rest, and a share can be rerun against the snapshot it was made on. Closed rows older than 30 days are pruned. Not chosen: changing rows in place by key (a question asked during the load could mix two nights) and a full nightly reload (writes everything, which Free can't hold). Tasks 1, 2.
5. **Decided Dec 7 (Craig: "Publish anyway"): when the D1 load fails.** The files still publish; D1 keeps the last snapshot it finished, answers name that date, and the night's log marks the failure. Not chosen: blocking the publish until D1 loads, which would let a live-layer failure hold back the trusted core. Task 3.
6. **Decided Dec 7 (Craig: "On the site"): where the API lives.** A Pages Function at `site/functions/api/`, same origin as the site and `/data`, bound in the dashboard like `RECEIPTS_DATA`. Not chosen: a standalone Worker in `worker/` with its own route and domain. The vote-day cron needs a standalone Worker either way (Pages has no cron), so `worker/` arrives with that. Tasks 5 to 9.
7. **Decided Dec 7 (Craig: "Test decides"): which AI writes the query.** A public test set decides. Forty-odd real questions, each with the rows a correct query returns, run against D1 built from a fixture snapshot; a model ships only if it passes the set. Workers AI is tried first (no new account, free allocation); another provider is tried only if none passes and Craig agrees to its account and cost. Not chosen: Workers AI with no test set, or a paid provider from the start. Task 7.
8. **Decided Dec 7 (Craig: "Check the SQL"): how the query is kept read-only.** The Function parses the AI's SQL and accepts only one `SELECT` or `WITH` (no `RECURSIVE`) over an allowlist of `ask_*` views and their columns, with no `PRAGMA`, `ATTACH`, comments, extra statements or functions outside a short list; it adds `LIMIT 500`. After the run it checks D1's `rows_written` is 0 and alarms if not. Not chosen: fixed query templates only (safer, answers fewer questions) or templates with guarded SQL as fallback. Tasks 5, 6.
9. **Decided Dec 7 (Craig: "Records only"): what the visitor sees with the rows.** The lit chamber, the rows as a table with plain column labels from the schema, each row's filing link, the snapshot date, and the query behind "How we got this". No AI-written words. Not chosen: one AI line restating what the query looks for, which option B ruled out. Task 11.
10. **Decided Dec 7 (Craig: "Limits and cap"): abuse and cost limits.** Every AI call goes through AI Gateway with a per-visitor rate limit and a daily spend limit; when either is hit, the box shows the sample questions and says it's busy. Not chosen: adding a Cloudflare Turnstile check before the first question, or no limits until public launch. Tasks 8, 9.
11. **Decided Dec 7 (Craig: "Own bucket"): where shared answers live.** A new bucket, `receipts-shared`, bound as `RECEIPTS_SHARED`. The record bucket keeps no write path and can take step 3's bucket lock as planned. Each share is stored once by its content hash and kept forever. Not chosen: a `shared/` prefix in `receipts-data`, since a Pages binding can't be limited to a prefix. Task 9.
12. **Decided Dec 7 (Craig: "Keep misses 30 days"): what the live layer keeps about questions.** Counts (asked, answered, refused, not answerable), plus the text of each question the ask box couldn't answer, kept 30 days with no IP, visitor ID or other request data. Misses go to `RECEIPTS_SHARED/misses/<date>/<random id>.json` (`{question, reason, snapshot_id, asked_on}`, the date only), and a lifecycle rule on that prefix deletes them after 30 days; the record and D1 stay unwritten. A line under the box says unanswered questions are kept 30 days to improve it. Answered questions are stored only inside a share the visitor chose to make. Not chosen: counts only. Tasks 8, 11.
13. **Decided Dec 7 (Craig: "Own hidden page"): what ships.** One hidden page, `/receipts/explore`, `noindex`, linked from the footer's preview group: the chamber with chips, the ask box with sample questions, the answer and Share. Tabs (Members, Donors, Bills) wait for their own steps. Not chosen: the ask box on the congress proof page. Tasks 10, 11.
14. **Decided Dec 7 (Craig: "Build it now"): the vote-day roll-call cron.** An empty Worker in `worker/` with an hourly cron, built now (Task 13). Its handler does nothing yet because no roll calls are fetched; the votes layer fills it in. It has no route and no `workers.dev` address, so it needs no domain, and it uses 1 of the free plan's 5 cron triggers. Not chosen: leaving it for the votes layer. Task 13.

## Setup only Craig can do

Exact names matter: the code reads them. Nothing here is needed until the task that names it.

1. **Nothing for choice 3:** Craig stays on Workers Free (Dec 7).
2. **Create the D1 database** `receipts` (Workers & Pages, D1, Create). Location: automatic. Task 2.
3. **Create an API token** (My Profile, API Tokens, Custom token) with only **Account, D1, Edit**, on this account only. Add it as GitHub secret `CLOUDFLARE_API_TOKEN`, and the database's ID as variable (not secret) `D1_DATABASE_ID`. Task 3.
4. **Bind D1 to the Pages project:** Settings, Bindings, Add, D1 database. Variable name `RECEIPTS_DB`, database `receipts`, Production and Preview. Task 5.
5. **Bind Workers AI:** Settings, Bindings, Add, Workers AI. Variable name `AI`. Task 7.
6. **Create an AI Gateway** named `receipts-ask` (AI, AI Gateway) with a rate limit and a daily spend limit; numbers come from Task 7's measurements. Task 8.
7. **Choice 11:** create R2 bucket `receipts-shared` (public access off) and bind it to the Pages project as `RECEIPTS_SHARED`, Production and Preview. Task 9.
8. **Choice 12:** on `receipts-shared`, add a lifecycle rule deleting objects under `misses/` 30 days after upload (Settings, Object lifecycle rules). Task 8.
9. **Choice 14:** create a second API token with only **Account, Workers Scripts, Edit**, on this account only, and add it as GitHub secret `CLOUDFLARE_WORKERS_TOKEN`; add the account ID as variable `CLOUDFLARE_ACCOUNT_ID`. Kept apart from the D1 token so the nightly run can't deploy code. Task 13.

## Global Constraints

- Everything steps 3 and the Congress step require still holds: integer cents, `null` never `0`, `source_id` on every filed row, create-once publishing, generated types never edited by hand.
- D1 is a copy. Nothing reads D1 to build a screen file, a figure or a check; the archive stays the source of truth, and D1 can be dropped and reloaded from it.
- The AI sees the question, the view schema and the written examples, never a row. Nothing it writes reaches the visitor except the query, shown as a query.
- Every answer carries the snapshot ID it ran on. A share pins it.
- The Function writes only to `RECEIPTS_SHARED`: create-once shares, and unanswered questions under `misses/` (choice 12). It has no code path that writes `RECEIPTS_DATA` or D1; its tests use stores that throw on write.
- A share stores rows the Function produced by rerunning the query. It never stores rows sent by the browser.
- The ask box's prompt, view list and test set are public files in the repo, like the bloc rules, so anyone can see what the AI is told.
- Craig's rule (Dec 7): before Craig is asked to merge any PR that touches the pipeline, Pipeline (nightly) runs as a dry run on the PR branch with real data, and the ask comes only when it's green.
- One change per commit; docs move with the code; US spelling; no em-dashes. Nothing merges and nothing goes public without Craig's go-ahead.

## Review Focus

1. **A query that tries to write or escape.** `DROP`, `INSERT`, `PRAGMA`, `ATTACH`, two statements, a statement hidden after a comment, a table outside the allowlist, `WITH RECURSIVE`. Each refused before D1 sees it. Pinned in Task 5.
2. **A question asked while D1 loads.** The answer comes from the previous snapshot, whole, and names it. Pinned in Task 2.
3. **A share opened after the data moved.** The frozen rows show as shared; "changed since" names what moved, or says the query no longer runs if a view changed shape. Pinned in Task 9.
4. **The free allowance runs out.** D1 or Workers AI refuses; the box shows sample questions and says why in plain words, and nothing else on the page breaks. Pinned in Task 8.
5. **A question the record can't answer.** "We can't answer that from the filings yet" with the sample questions, never an empty chart that reads as "none". Pinned in Task 6.
6. **A huge answer.** A query returning every committee gift is cut at 500 rows and says so. Pinned in Task 5.

---

# The tasks

## File structure after this step

| Path | Responsibility |
| --- | --- |
| `pipeline/model/d1.py` | `CREATE TABLE` and `ask_*` views generated from the published dataclasses |
| `pipeline/publish/d1.py` | loads a snapshot's archive into D1, changed rows only, pointer flipped last |
| `pipeline/dbt/models/screens/explore_screen.sql` | `explore/1`: the seats and marks the chips filter (choice 1) |
| `rules/ask/prompt.md`, `rules/ask/views.md`, `rules/ask/questions.yml` | what the AI is told, what it may query, and the public test set |
| `site/functions/api/guard.ts` | parses and allows or refuses a query |
| `site/functions/api/ask.ts` | question to query to rows |
| `site/functions/api/share.ts`, `site/functions/api/shared/[hash].ts` | freeze and reopen an answer |
| `site/src/pages/receipts/explore.astro` | the hidden explore page |
| `worker/src/index.ts`, `worker/wrangler.toml` | the vote-day cron Worker, empty until the votes layer (choice 14) |
| `.github/workflows/worker-deploy.yml` | tests the Worker on PRs and deploys it from `master` |

### Task 1: D1 schema from the dataclasses (choices 2, 4)

**Files:** `pipeline/model/d1.py`, generated `pipeline/d1/schema.sql`, `pipeline/tests/test_d1_schema.py`.

**Interfaces:** one table per published table chosen in choice 2 (with `employer_gifts`), each with the dataclass's columns plus `valid_from` and `valid_to` (snapshot IDs), a `loaded` table holding each table's current snapshot, and one `ask_<table>` view per table showing rows valid at its snapshot. Column comments come from the dataclass field docs and feed `rules/ask/views.md`.

- [ ] **Step 1: Failing tests:** the committed `schema.sql` equals the generator's output; every money column is `INTEGER`; every view filters on `loaded`.
- [ ] **Step 2:** Run `pytest pipeline/tests/test_d1_schema.py -q`. Expected: FAIL.
- [ ] **Step 3:** Write the generator.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Generate D1's schema from the published tables`.

### Task 1a: Gifts by employer (choice 2)

**Files:** `pipeline/dbt/models/published/employer_gifts.sql`, `pipeline/model/published.py`, `_contracts.yml` (regenerated), tests.

**Interfaces:** `employer_gifts`: `candidate_id`, `employer` (as filed, trimmed and upper-cased, nothing else merged), `amount_cents`, `contribution_count`, `rows_thru`. Non-memo itemized individual gifts (types 15 and 15E), the same rows the member totals count. Blank employers group as `null`, shown as "not filed". A test checks each candidate's rollup sums to their itemized individual total. "RETIRED", "SELF-EMPLOYED" and "NONE" stay as filed; any merging of spellings would be a published rule like the bloc rules, and none is in this step.

- [ ] **Step 1: Failing tests:** sums match the member total; memo rows are left out; a blank employer groups as `null`.
- [ ] **Step 2 to 4:** Run (FAIL), build, run (PASS), then the nightly dry run; record the row count, which sets how long the first D1 load takes on Free (choice 3).
- [ ] **Step 5: Commit.** `Publish individual gifts summed by employer`.

### Task 2: Load a snapshot into D1 (choices 3, 4)

**Files:** `pipeline/publish/d1.py`, `pipeline/tests/test_publish_d1.py`.

**Interfaces:** `python3 -m publish d1 --snapshot ID` reads `archive/<ID>/*.parquet`, compares each row's hash by primary key with the rows valid in D1, inserts new and changed rows with `valid_from = ID`, closes replaced and vanished rows with `valid_to = ID`, then sets that table's row in `loaded` to `ID` in a final batch. A table whose load spans nights finishes the snapshot it started before taking a newer one. It sends batches through D1's REST API and stops before the free plan's daily write allowance (choice 3), resuming the next night, with tables loaded smallest first. Tests run the same SQL against Python's `sqlite3`.

- [ ] **Step 1: Failing tests:** a first load then a second with one changed and one vanished row writes three rows, not the table; reading the views between the batches and the pointer flip still shows the first snapshot; a load stopped at the write allowance resumes where it stopped.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the loader.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `Load each snapshot into D1, changed rows only`.

### Task 3: Run the load nightly (choice 5)

**Files:** `.github/workflows/pipeline-nightly.yml`, `pipeline/tests/test_workflow.py`.

A step after the publish runs the loader with `CLOUDFLARE_API_TOKEN`. Its failure marks the run and leaves the files published (choice 5a). Then the nightly dry run on the branch; record rows written, time and D1's size.

- [ ] **Commit.** `Load D1 after each nightly publish`.

### Task 4: The explore file (choice 1)

**Files:** `pipeline/model/screens.py` (`ExploreScreen`, `explore/1`), `explore_screen.sql`, generated TypeScript, tests.

**Interfaces:** each seat of the current Congress with `chamber`, `party`, `caucus`, `candidate_id`, `blocs` (with amounts), `current_mark`, `career_mark`, and `figures`. Built from the Congress step's `seats` and `clean_marks`.

- [ ] **Step 1: Failing tests:** 435 House and 100 Senate seats; a seat with no money has `null` amounts.
- [ ] **Step 2 to 4:** Run (FAIL), build, run (PASS), then the nightly dry run.
- [ ] **Step 5: Commit.** `Publish the explore file for the filter chips`.

### Task 5: The query guard (choice 8)

**Files:** `site/functions/api/guard.ts`, `guard.test.ts`.

**Interfaces:** `guard(sql: string, views: AllowList): { ok: true; sql: string } | { ok: false; reason: string }`. Returns the query with `LIMIT 500` applied. The parser is picked here, the smallest maintained one that parses SQLite's `SELECT`, pinned with `==`.

- [ ] **Step 1: Failing tests:** every case in Review Focus 1 refused with a reason; a valid join of two `ask_*` views passes; a `LIMIT 10000` becomes 500.
- [ ] **Step 2 to 4:** Run (FAIL), write, run (PASS).
- [ ] **Step 5: Commit.** `Refuse any query that isn't one read of the allowed views`.

### Task 6: The ask endpoint

**Files:** `site/functions/api/ask.ts`, `ask.test.ts`, `rules/ask/prompt.md`, `rules/ask/views.md`.

**Interfaces:** `POST /api/ask` with `{question}` returns `{snapshot_id, query, columns, rows, truncated}` or `{unanswerable: true}`. Rows about members always carry `candidate_id`, so the chamber can light them. The AI may answer `UNANSWERABLE` instead of SQL. Tests use a fake AI and an in-memory D1 that throws on write.

- [ ] **Step 1: Failing tests:** a fake AI's query runs and returns rows with the snapshot ID; a refused query returns the guard's reason, not D1's error; `UNANSWERABLE` gives Review Focus 5's state.
- [ ] **Step 2 to 4:** Run (FAIL), write, run (PASS).
- [ ] **Step 5: Commit.** `Answer ask-box questions with one guarded query`.

### Task 7: Pick the model by the test set (choice 7)

**Files:** `rules/ask/questions.yml`, `site/scripts/ask-eval.ts`.

Each question names the rows a correct answer returns. The script runs every question through a model against D1 built from a fixture snapshot and reports passes, refusals and Neurons used. Craig sees the table before a model is set in the Function; the measured Neurons per question set the AI Gateway limits (setup item 6).

- [ ] **Commit.** `Add the ask box's public test set`, then `Use <model> for the ask box` once one passes.

### Task 8: Limits and counts (choices 10, 12)

**Files:** `ask.ts`, tests.

Calls go through AI Gateway `receipts-ask`. A gateway limit, a D1 daily limit or a Workers AI refusal returns `{busy: true}`. Per choice 12, counts are kept, and each unanswerable question is written to `RECEIPTS_SHARED/misses/<date>/<random id>.json` with only `{question, reason, snapshot_id, asked_on}`; nothing from the request headers is read into it.

- [ ] **Failing tests:** a miss file holds exactly those four keys; an answered or refused question writes no miss; `asked_on` is a date with no time.

- [ ] **Commit.** `Fall back to sample questions when the ask box is busy`.

### Task 9: Share and reopen (choice 11)

**Files:** `share.ts`, `shared/[hash].ts`, tests.

**Interfaces:** `POST /api/share` with `{question, query, snapshot_id}` reruns the guarded query against that snapshot's rows, stores `{question, query, snapshot_id, columns, rows, shared_at}` at `RECEIPTS_SHARED/<sha256>.json` create-once, and returns the hash. `GET /api/shared/<hash>` returns the file plus a rerun on today's snapshot and the changes, per ARCHITECTURE.md's Versioning.

- [ ] **Step 1: Failing tests:** sharing twice stores once; rows sent by the browser are ignored; a changed figure is named; a query that no longer passes the guard reopens frozen with "can't recheck".
- [ ] **Step 2 to 4:** Run (FAIL), write, run (PASS).
- [ ] **Step 5: Commit.** `Freeze shared answers in their own bucket`.

### Task 10: Sample questions

Six to ten sample questions with answers precomputed by the nightly pipeline into a screen file, so they cost no AI call and show when the box is busy or a question is unanswerable.

- [ ] **Commit.** `Precompute the ask box's sample questions`.

### Task 11: Hidden explore page (choices 1, 9, 13)

**Files:** `site/src/pages/receipts/explore.astro`, the chamber drawing shared with `/receipts/congress`, the footer's preview group, tests.

Chips from the explore file; the ask box; answers light seats, list rows with filing links, show the snapshot date, and keep the query behind "How we got this"; Share copies the link. `noindex`, linked from the footer's preview group.

**Done when:** Craig asks a question on his phone and sees seats light up with rows that tap through.

### Task 13: The empty vote-day cron Worker (choice 14)

**Files:** `worker/package.json`, `worker/wrangler.toml`, `worker/src/index.ts`, `worker/test/index.test.ts`, `.github/workflows/worker-deploy.yml`.

`wrangler.toml` names the Worker `receipts-votes`, sets `workers_dev = false`, no routes, and `[triggers] crons = ["0 * * * *"]`. `index.ts` exports only a `scheduled` handler that logs "roll calls not fetched yet" and returns; it has no `fetch` handler and no bindings, so it can reach nothing. Hourly on every day, not just vote days, until the votes layer knows the House and Senate schedules.

- [ ] **Step 1: Failing test:** calling `scheduled` with a fake controller resolves, makes no network call (global `fetch` stubbed to throw), and logs the one line.
- [ ] **Step 2 to 4:** Run (FAIL), write, run (PASS).
- [ ] **Step 5: Deploy workflow.** On PRs touching `worker/`, run the tests. On push to `master` touching `worker/`, and on manual dispatch, run the tests and then `wrangler deploy` with secret `CLOUDFLARE_WORKERS_TOKEN` and variable `CLOUDFLARE_ACCOUNT_ID`.
- [ ] **Commit.** `Add the empty vote-day cron Worker`.

**Done when:** the Worker shows in Craig's dashboard with one hourly cron trigger, and its log shows the line once an hour.

### Task 12: Docs

ARCHITECTURE.md (what D1 holds, where filters run, the guard, the shared bucket, the cron Worker), README status, SPEC.md's "Needs a server or AI" table (D1 in place of Neon), and a Methodology section on how the ask box works, linking the prompt and test set. One commit with the last code task it describes.

---

## Open risks

- **A correct query for the wrong question.** The guard keeps queries safe, not right. A model can answer a nearby question with real records. The test set, the shown query and Share's rerun are the defenses (choice 9 keeps AI words out). Kept misses (choice 12) show where the box falls short.
- **Free plan ceilings.** 100,000 written rows a day and 10,000 Neurons a day are small. A busy day can exhaust the ask box by afternoon; Review Focus 4 keeps the page honest when it does.
- **Model churn.** Workers AI moved some models to Paid in July 2026. The test set makes a swap a measured change, not a guess.
- **D1 runs in one place.** Answers far from the database's region are slower; read replication can come later if it matters.
- **The employer rollup's size.** Candidate-by-employer rows could run to hundreds of thousands or more once the Senate joins; Task 1a measures it. On Free it lands last, after the smaller tables, and the ask box says it isn't loaded until it is.
- **Employer spellings.** "Lockheed Martin" and "LOCKHEED MARTIN CORP" stay separate rows as filed, so a query can undercount an employer. The rows shown make that visible; merging spellings is a later published rule.
- **What visitors type.** A kept miss may hold a name or detail the visitor typed. No IP or ID is kept with it, the box says misses are kept, and they are deleted after 30 days.
- **Pruning versus shares.** A share older than 30 days reruns only against today's snapshot; its own frozen rows are still exact.
- **The Congress step's tables may change shape** while it's built. Task 1 generates from whatever is merged, so this step starts after it lands.

## After this plan

The votes layer: roll calls, bills and lobbying positions, filling in the vote-day cron Worker from Task 13 and narrowing it to vote days. Then the Members, Donors and Bills tabs on top of this page, and the ask box's open question 1 (AI prose with citations) if Craig wants it.
