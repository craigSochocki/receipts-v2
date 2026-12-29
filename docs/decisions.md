# Decisions

Settled calls, newest first. Each entry names the decision and
where it is specified in full.

## Member search: ZIP code and "Use my location" — 2026-12-17

Second part of the header search Craig picked (Dec 17, "Header search"; ZIP fallback for location and a split ZIP
shown as House members to pick from, from the Dec 6 verdict design).

1. **ZIP lookup uses the 120th Congress maps**, because the member list already shows the 120th (seats.sql) and nine
   states redrew. Census has no ZIP file for them yet, so `pipeline/districts/zip_districts.py` joins the 120th
   block equivalency file to the 2020 ZCTA-to-block file and lists each ZIP's districts by share of its land. Output:
   `site/public/zip-districts/120/<first 3 digits>.json`, so a lookup downloads one small file. Run by hand
   (`PYTHONPATH=pipeline python -m districts.zip_districts --out site/public/zip-districts`) once per Congress
   and the files committed; Craig chose to allow www2.census.gov over a workflow (Dec 17).
2. **Location** goes from the browser to `functions/api/district.ts`, which asks the Census geocoder (coordinates
   rounded to 5 decimals, nothing stored, `no-store`). It answers every Congress district layer the geocoder has
   plus the ZIP code tabulation area. The page uses the district for the Congress the member list shows, and when
   the geocoder lacks that Congress's map it falls back to the ZIP files, so a split ZIP asks the visitor to pick.
3. **Results**: "Your House member" (one row, or bordered rows to pick from with "ZIP spans N House districts"),
   then "Your senators". A 5-digit query in the search box switches to ZIP lookup.

## Member profile: Democracy Engine named, its money split by donor bloc — 2026-12-17

Craig picked "Name it, show bloc split" (Dec 17, 2026, 9:24 AM) for how a profile shows money a conduit passes
on, and answered "Build it" to the sketch. A test on 2025-26 filings found 47% of Democracy Engine's money came
from donors who mostly give to an AIPAC-and-business bloc of PACs.

1. **Conduits are listed** in `rules/macros/conduits.sql` (`conduit_committee_ids`), from the `democracy_engine`
   row of `named_committees`. Every 24K row a conduit files is donors' earmarked money: FEC's bulk file has no
   description, but Democracy Engine's own filings call these checks "aggregated earmarked donations" (e.g. its
   $18,719.31 check to Janelle Stelson, image 202606189870800745).
2. **The funder row keeps its name** with a "conduit" tag. Every gift under it is marked passed on from a donor.
3. **Donor blocs** (`int_donor_pac_gifts` → `int_pac_links` → `int_pac_blocs` → `int_donor_blocs`,
   `pipeline/fec/donor_blocs.py`): a donor is last name | first given name | ZIP5 (IND rows only, memo rows out,
   rows ActBlue, WinRed and conduits file left out). Two PACs (types N, Q, O, V, W) are linked when at least 10
   donors give to both; a PAC needs 50 donors; a donor counts toward links if they give to 2 to 40 PACs. Link
   weight is shared donors over the geometric mean of the two PACs' donors. Louvain (networkx, resolution 1.0,
   seed 7) splits the PACs into blocs. A bloc takes the name of the first listed anchor it holds
   (`rules/seeds/donor_bloc_anchors.csv`), else "Other PACs". A donor's bloc is the one their PAC money mostly
   went to; a donor with no PAC gifts is "No PACs"; a conduit's lump check is "Donors not named in filings".
4. **The blocs are algorithm output, not a published per-match rule** (the Dec 6 bloc rule is "published rules,
   each match shows its rule, disputable"). Craig chose the split knowing this; the method and anchors are
   published on How we know (`/receipts/app/method#donor-blocs`), and the page says a bloc says where a donor's
   other money goes, not why they gave. Bloc lines can shift a little night to night as filings arrive.
5. **Clean and the corporate PAC figure leave conduit checks out** (`clean_marks`, `candidate_bloc_money`), the
   same as other earmarks: the money is the donors', not the conduit's. This is the Dec 7 rule ("Clean rule not
   counting DE earmarks for now") applied to the lump rows it had missed. The corporate PAC bloc rule itself is
   unchanged.
6. **This campaign only** for now (2025-26 itemized gifts). Lifetime funders don't split yet.

## Member profile: money across all cycles — 2026-12-16

Craig asked Dec 16, 2026 to see a member's lifetime contributions, "not just 2026 but also the option for
all cycles", and picked "Switch plus race bars" from the sketch.

1. **A switch, This campaign | All cycles,** sits above the profile's money. All cycles shows one bar per
   two-year cycle; each bar taps open that cycle's campaigns with their filed figures.
2. **Every race, every office:** the races are every FEC candidate ID the member has held
   (`money_windows`, career windows), House, Senate and President alike, each labeled with its office.
3. **Each campaign's own summary report:** closed cycles come from FEC's all-candidates file `weball`
   (from 1980), this cycle from `webl`. Itemized individual gifts aren't kept before 2022, so the
   all-cycles figure is the campaign's reported contributions: individuals + other committees + parties
   (`career_money`). It is not the same measure as this campaign's itemized figure, and the page says so.
   Total receipts (loans, transfers, the candidate's own money) ride along but aren't added in.
4. **Lifetime funders:** committees that gave in any race (pas2 24K/24Z, memo and earmark rows out),
   netted per cycle against refunds the same way as this campaign's funders (`career_funders`). The
   screen carries the 25 biggest and the count of all.
5. **weball is a closed-cycle family:** the monthly closed-cycles fetch stores it with the rest. Until a
   monthly run has stored it, the nightly restore fetches any missing family straight from FEC.
6. **The candidate's own money gets its own line (Dec 17):** a check of Chris Murphy against FEC matched
   to the cent except his own gifts ($100 in 2006, $2 in 2013–18), which FEC's total contributions
   counts. Craig picked "Add it as its own line": each campaign shows `CAND_CONTRIB` as "Their own money",
   only when it isn't zero, and the all-cycles total stays people + committees + parties, so a
   self-funder's money never reads as raised. Candidate loans stay out, since a loan can be paid back.

## Review queue: calls saved from a locked page — 2026-12-15

Craig approved the design on Dec 14, 2026; built Dec 15 ("prioritize improving that review queue ui").

1. **One item at a time, blind:** `/receipts/review` shows one waiting proposal with names and parties
   hidden, the count waiting, an optional reason, and Approve and Reject buttons sized for a phone.
   Built in `site/src/lib/review.ts` and `site/src/pages/receipts/review.astro`.
2. **A press saves to D1 at once** (`review_calls` table, `site/functions/api/review/calls.ts`) and the
   card shows a SAVED stamp with a 10-second Undo; then the next item comes up (or press Next). The
   server allows an undo up to 30 seconds after the save, and only before the call is copied. A second
   call on the same item replaces the first. The page skips items already called on the same proposal.
3. **The record stays in the repo:** `data.nightly.review-calls` (06:30 UTC, half an hour before the
   nightly) copies calls saved more than a minute ago into `rules/seeds/review_decisions.csv`, commits
   to master, then marks them copied in D1 (`pipeline/exporters/review_calls.py`). A new call replaces
   the seed row for the same proposal. If GitHub starts it late, the calls go into the next night's build.
4. **The reason is optional:** the seed's `reason` column may be empty; `reviewed_matches` publishes an
   empty reason as null.
5. **Locked twice:** Cloudflare Access guards `/receipts/review*`, `/dev*` and `/api/review*`, and the
   function itself checks the Access token (team domain, audience tag, signature, expiry). With
   `ACCESS_TEAM_DOMAIN` or `ACCESS_AUD` unset it saves nothing (fails closed). Preview deploys can show
   the queue but can't save.

Craig's one-time setup in the Cloudflare dashboard:

1. Zero Trust: if asked, pick a team name (your team domain is `<team>.cloudflareaccess.com`) and the
   Free plan.
2. Access, Applications, Add an application, Self-hosted. Name it "Receipts admin". Add three
   destinations on `receipts-v2.pages.dev`, with paths `receipts/review*`, `dev*` and `api/review*`.
3. Add a policy: action Allow, include Emails, your own address. The default login (a one-time code
   by email) is enough.
4. Save, then copy the application's Application Audience (AUD) tag.
5. Workers and Pages, receipts-v2, Settings, Variables and Secrets, Production: add `ACCESS_TEAM_DOMAIN`
   (`<team>.cloudflareaccess.com`) and `ACCESS_AUD` (the tag). Then redeploy the latest production
   deployment so the function sees them.

## No sample runs and no recorded downloads for now — 2026-12-15

- Dropped two of the four CI ideas from Dec 15 (Craig, Dec 15, 2026: "Drop both").
- A small fixed sample for dry runs: a full dry run takes about 10 minutes now, mostly fetching, and FEC's
  bulk files come whole, so a sample would save about 3 to 5 minutes. It would make the data diff report
  show most rows as removed, and it would miss problems that only full data has, like the one long row
  that broke the D1 load.
- Recorded downloads for tests: the tests already run offline on small saved files for every source
  (`pipeline/tests/fixtures/raw`). Those are hand-made, so they can drift from FEC's real format.

## Stored downloads stay while a night uses them — 2026-12-15

- Each night's downloads are stored once by checksum under `raw/`, which R2 deletes 7 days after upload.
  A file that didn't change for a week (the current members list) expired while every later night's
  manifest still pointed at it, so PR 219's dry run (run 49470488538) couldn't put last night back.
- Now each night rewrites the copies it reuses in place, so the 7 days count from the last night that used
  them. Files no night uses any more still expire after 7 days, as decided Dec 6.
- A dry run whose restore fails now stops treating last night as restored and fetches every source. Before,
  the failure was hidden and the run went on without the missing files.

## Dry runs report how the data changed — 2026-12-15

- Every dry run compares its published tables with the latest published snapshot, row by row
  (`pipeline/publish/diff.py`): rows before and after, and rows added and removed, for each changed table.
  Unchanged tables are counted, not listed (Craig, Dec 15, 2026: "Do all four").
- A PR's dry run posts the report as one comment, which its later runs update. A dry run by hand shows it in
  the run's summary. Read only: the report never writes to the bucket, and it never fails the run.
- When the dry run fetched fresh downloads, the report says so, since new filings change rows too.

## Dry runs fetch only the sources a change touches — 2026-12-15

- A PR's dry run restores last night's downloads, then fetches over them only the sources whose code the
  PR changes (`pipeline/fec/fetch_plan.py`). Code every source shares (the fetch dispatcher, the reuse code,
  the workflow) fetches every source but the campaign site crawls.
- The crawls (campaign websites at FEC, live campaign pages, Internet Archive captures) fetch only when their
  own code changes. On Dec 15 they took about 19 of the nightly fetch's 23 minutes.
- Master's build is reused only when the dry run fetched nothing over last night; otherwise it builds in full.
- Scheduled runs still fetch every source. A dry run that can't restore last night fetches everything.
- Dropped: asking GovInfo whether its bill files changed. They take about a minute a night.
- The nightly crawls run apart, in data.nightly.crawls at 06:00 UTC, an hour before the nightly (Craig,
  Dec 15, 2026: "I want the nightly split"). Each crawl run picks up its pages from the last one and stores
  what it saved under `crawls/manifests/` in R2 (`pipeline/publish/crawls.py`). The nightly puts the newest
  crawls back instead of crawling, so its fetch drops from about 23 minutes to about 4.
- Before the first crawl run, the nightly puts back last night's crawls. If none can be put back, it crawls
  itself, as before. A crawl run that's late or failed leaves the nightly on the previous run's pages.
- A dry run's restored night, and any fetch that reuses last night, take the newest crawl run's pages.

## Dry runs reuse master's build and rebuild only what a change touches — 2026-12-15

- Each real run on master keeps its dbt build (the database, the published tables and dbt's manifest) in the
  Actions cache, named by that night's downloads (Craig, Dec 15, 2026: "Do all four").
- A dry run built from last night's downloads restores master's build of that same night and runs
  `dbt build --select state:modified+`: the changed models, seeds and macros' models, everything that reads
  them, and their tests. The rest is master's, already checked that night.
- The cache key is the night's snapshot, so master's build is only ever paired with the downloads it was
  built from. No match (a dry run that fetched, or no master build of that night yet) builds everything.
- A fixture test (Dec 15) rebuilt 18 of 373 nodes in 5 seconds after a one-line change to member_marks,
  against 19 seconds for the whole fixture build.
- Gain today is for dry runs that reuse last night's downloads. A PR's automatic dry run still fires only
  when it changes fetching, and those fetch and build everything.

## Quick dry runs read the bills, and stale runs stop — 2026-12-15

- A dry run that reuses last night's downloads now unpacks each zip of many files (GovInfo's bills, votes,
  saved campaign pages) the way the fetch does. Before, the build found no bill files, so bill_details had
  0 rows and run 49453031100 passed without testing the D1 fix it was meant to check.
- A newer commit on a PR cancels the older commit's checks and site build. Master's runs each finish.
- A dry run started by hand gets its own group per branch, like a PR's, so it no longer holds up or
  replaces the nightly run (on Dec 14 a waiting dry run cancelled the scheduled run).
- When a PR merges or closes, pr.closed.cleanup cancels anything still running on its branch
  (Craig, Dec 15, 2026: "Do we automatically clean up those other checks").

## D1 load: statements measured in bytes, long rows sent alone — 2026-12-15

The nightly D1 load failed from the 2026-12-13 snapshot on with SQLITE_TOOBIG
"statement too long", on the bill_details inserts (run 49410665985). D1 refuses a
statement over 100,000 bytes, and the loader measured its multi-row inserts in
characters, which a long CRS bill summary or curly quotes push past the limit.

- Multi-row inserts fill to 90,000 UTF-8 bytes, not characters.
- A row too long to fit a statement by itself goes alone, with its text as bound
  values, which don't count toward the statement's length. It is stored exactly as
  before, so the row's hash and the diff are unchanged.
- The local SQLite stand-in (tests and dry runs) now has D1's 100,000-byte limit,
  so a dry run catches a statement D1 would refuse.

Specified in `pipeline/publish/d1.py` (`insert_statements`, `SqliteD1`).

## Promises: where campaign sites come from — 2026-12-14

Craig, Dec 14, 2026: "Both", for how to find each candidate's
campaign site, the page promises are read from.

1. **FEC filings first, a hand-kept list fills the blanks.**
   Campaigns list a web address when they register with the
   FEC; that fetch needs an FEC API key and comes in a later PR.
   The list is `rules/seeds/campaign_sites.csv`, with where
   each address was found.
2. **Saved copies come from the Internet Archive's capture
   index** (`pipeline/statements/wayback.py`): HTML pages served
   whole, one row per page version, in
   `stg_wayback__campaign_captures`.
3. **A campaign runs from January 1 of the year before the
   election through election day.** The step 5 plan's reading
   (from the candidate's FEC filing for that election) needs
   the FEC API too, so this simpler window stands until then.
4. **The list starts with the four party leaders in Congress**,
   two from each party, as the most-looked-up members. Thune is
   left out until his campaign site is confirmed.

## Previews read the live site's data — 2026-12-14

Preview deploys had no data: the R2 bucket is bound to production
only, so `/data` failed there and screens that load records (the
verdict) showed nothing. When no bucket is bound, `/data` now reads
the same path from https://receipts-v2.pages.dev. Read-only, as
before. Production keeps reading its bucket, and never fetches
itself.

## Verdict receipt: why the stamp — 2026-12-14

Craig, Dec 14, 2026: "Build it" on the redesign sketch.

1. **One sentence under the stamp and percent,** led by the
   stamp's words (Earned it / On notice / Not for you; "No score
   yet" when there is no match score). Built in
   `site/src/lib/verdict-why.ts`.
2. **Each claim is a bordered chip** with a small arrow: right
   when closed, down when open. No + or − signs.
3. **A tap unfolds the claim's figures in place,** right under the
   chip, and the sentence carries on after it.
4. **Claims without data are labeled PLACEHOLDER** and show dashes:
   promises (not in the data yet) and voters vs funders (needs polls
   and funder positions). The money claim reads the published Clean
   mark and opens the AIPAC figure; the ladder rung is PLACEHOLDER
   until SPEC question 8 is answered. With no Clean mark, the money
   claim is left out.
5. **The old money line below the stamp is gone**; its figures now
   sit in the money chip. The bill rows below the dashed rule stay.
6. **The share card carries the same sentence with every chip
   closed.** Its chips still open in the share sheet; what is shared
   stays a line of text and a link.
7. **No anti-democracy box yet:** the result had none before and
   there is no anti-democracy data to show; its SPEC rules are
   unchanged.

## Audit fixes: merge rules, test speed, dry run — 2026-12-14

Craig, Dec 14, 2026: fix items 3, 5 and 6 of the read-only
inefficiency audit, one small PR each.

1. **Merge rules:** `AGENTS.md` now carries the channel's merge
   rules (site-only PRs and small visual fixes merge on green; new
   screens and toys wait for a preview and Craig's OK; pipeline and
   fetching PRs get the dry run and Craig merges them).
   `CUTOVER.md` and `HANDOFF.md` point to it. Superseded Dec 22, 2026
   (Craig): "From now on merge all PRs when they're ready."
2. **Status in one file:** `HANDOFF.md` is the status file, and
   only the last PR of a stack updates it. PRs no longer update
   README status by rule; a doc changes when what it describes
   changes.
3. **Test speed:** dbt test worlds are built once per module
   instead of once per test. Same tests, same assertions.
4. **Dry run triggers:** the nightly workflow runs on a pull
   request only when it changes fetch code; it can still be run by
   hand (`workflow_dispatch`). The exact paths are in
   `.github/workflows/pipeline-nightly.yml`.

## Learn real moments — 2026-12-14

Craig, Dec 14, 2026: "Take all 12" of the picked real bills and
moments (candidates doc "Learn: real bill and moment candidates").

1. **One data file:** `site/src/lib/learn-course/real-moments.ts`
   holds each hand-picked moment by step number, with the official
   records it came from. The page renders it in the existing record
   box (`.why`) where the step's PLACEHOLDER line was, so it reads
   without JavaScript.
2. **Sources:** every figure is read from an official record the
   moment links: Clerk roll calls, the Senate's own records (the
   Congressional Record, the Senate Press Gallery), or GPO bill
   status. Congress.gov blocks automated reading, so bill histories
   are checked against GPO bill status; the Congress.gov link is the
   bill's standard page, for readers.
3. **What stays a placeholder:** the parts drawn from the reader's
   own rep (their vote, their committee seat) keep a narrower
   PLACEHOLDER line until the record has them.
4. **Fresh record stays too:** where a toy already shows the newest
   matching roll call from the nightly data, the hand-picked moment
   is added beside it (Learn decision 8: a teaching record plus a
   fresh one).
5. **Delivery:** one PR per toy, stacked by base branch. Craig,
   Dec 14: "Merge on green" for the real-bill PRs.
6. **Read the floor uses the real debate** (Craig, "Use real
   debate"): the clip is verbatim from the Congressional Record,
   July 20, 2023 (H3866-H3868), the debate on amendments en bloc
   No. 4 to H.R. 3935, trimmed to the procedural turns. That stretch
   has no unanimous consent request or quorum call, so its pauses
   are reserving, yielding, the question, demanding a recorded vote
   and postponing it. The step 162 check asks what reserving does to
   the minutes left (Craig, Dec 14: "Ask about reserving"), so it
   tests what the clip shows instead of unanimous consent.

## Learn at /learn — 2026-12-14

Craig, Dec 14, 2026: port the Learn prototype (claude.ai artifact
913e2c4c, version 1797050067-2ff2) into the site.

1. **Where:** a real Astro page at `/learn`, in the app frame.
   The app nav's Learn link points here. The older hub page at
   `/receipts/app/learn` is retired and redirects to `/learn`; its
   level pages and glossary stay for now, because the glossary
   term links across the app point to them.
   (Dec 23, 2026: the old start, Money and Elections pages, which
   nothing linked to, were removed and redirect to `/learn`. Claude's
   call while Craig was away; Craig has not confirmed it.)
2. **How it is built:** the steps are rendered by Astro, so their
   words read without JavaScript. The pinned picture and each toy
   are React islands (`@astrojs/react`) sharing one store
   (`site/src/lib/learn-course/store.ts`). This is the first React
   on the site.
3. **Kept from the prototype:** the scrollytelling (an
   IntersectionObserver picks the step at the 55% line; no scroll
   listener), CSS-transform motion for the cast of 9 dots, the
   noscript text, the seven chapters and seven levels, every toy
   including Read the floor, the predict-then-reveal checks, the
   "Jump to" links, and progress saved on the device.
4. **Data:** bill text, actions and votes come from the pipeline
   wherever it already publishes them. Everything else keeps the
   prototype's wording and carries a visible PLACEHOLDER label.
   No new real-looking numbers are invented; the toys' made-up
   bills and rooms of 9 are teaching fiction and say so.
5. **Delivery:** small stacked PRs, shell and routing first, then
   one toy per PR. Site-only PRs run the site checks only, no
   pipeline dry run. Craig merges.

## Learn feature — 2026-12-09

From the design interview with Craig; full plan in
`docs/plans/2026-12-09-learn-design.md`.

1. **Course or inline help: both, linked.** Learn has a course
   of tracks, and jargon anywhere in the app opens short help
   that links into the matching level.
2. **Shape of a level: record first.** A level opens on a real
   record, asks for one guess, explains, then sends the visitor
   to the record.
3. **Level names: two-digit number plus topic** (e.g.
   `07 Kill votes`). The school-age labels (Toddler,
   Kindergartner, etc.) are dropped.
4. **Progress: quiet ticks in the browser** (localStorage).
   No account, no score, no finish stamp.
5. **House and Senate: keep the fork at level 06** —
   `06H 07H` and `06S 07S`, rejoining at `08`.
6. **Jargon tap: bottom sheet.**
7. **Which words are marked: only a term's first use on each
   screen**, with a dotted underline.
8. **Examples: a hand-picked teaching record inside the
   lesson, plus a fresh one at the end** — the newest matching
   record from the nightly data.
9. **Guess step: one guess, then reveal** the answer and why.
   No retry, no score.
10. **Next track: close out Read the Floor first, then
    Money** (it can open on FEC filings the pipeline already
    fetches), **then Elections.**
11. **Senate path: mirror the House path.** 06S reads the
    Senate floor (unanimous consent, holds, who controls the
    floor); 07S shows the filibuster, where a cloture vote is
    often the real decision (60 vs 51). Copy is drafted and
    marked PLACEHOLDER until Craig approves it.
12. **Level name style: short topics, not questions.** The
    final Floor names are in the plan's section 9.
13. **Visuals wherever possible, from one shared kit:**
    chamber dots (reused from the money story) and a bill
    path strip. See the plan's section 10a.
14. **Dots and the guess: chamber dots stay grey until the
    guess, then fill in with the vote.** The fill is the
    reveal.

## Promises: campaign websites from FEC filings — 2026-12-14

- Each serving member's principal campaign committee (from the current cycle's cn.txt) is looked up in
  FEC's API, one request per committee, since only the one-committee record carries `website`.
- The key is FEC_API_KEY, or else CONGRESS_GOV_API_KEY (both api.data.gov keys; Craig: "i already have
  my API key in github").
- At most 150 new committees a night, 2 seconds apart, keeping last night's files, so the roster fills
  in over about four nights without nearing the 1,000-an-hour limit. A refused request stops the asking
  for the night and never fails the run.
- Not yet: asking again for a committee already saved (a website rarely changes); challengers' committees.

## Promises: every serving member's campaign site — 2026-12-14

- Campaign captures now cover every serving member: the host of the website their committee filed with
  the FEC, and the hand-kept list only where FEC has none (blank, or a social or donation page, which
  can't be asked for by host).
- The campaign is the member's last election: the year before their current term began, or the year it
  began for a special election.
- A past campaign's captures rarely change, so last night's lists are kept and each night asks for at
  most 60 new sites, 5 seconds apart, and stops after 10 minutes. The Archive took about 86 seconds a
  site in PR 207's dry run and turned 4 of 7 away, so it saves about 3 sites a night.

## Promises: our own copies of live campaign sites — 2026-12-14

- Craig: "Live sites now". The Archive is too slow to cover every member soon, and the 2026 winners'
  sites still show the campaign they won, until they are rewritten for the new term (around Jan 3).
- Each night saves, for every site not saved before, the home page and the issues pages it links to
  (addresses naming issues, priorities, platform and the like), and the issues pages those link to: up
  to 25 pages a site, as served, with the address asked for, the address served, SHA-256 and time saved.
- Pages robots.txt asks crawlers to skip are skipped; a page that redirects off the site isn't saved.
- Eight sites at once, one page a second within each site, and no new site after 20 minutes.
- Known limit, named in the methodology: our copy is taken after election day and only we hold it, so it
  isn't proof of what the site said before the election the way an Archive capture is. The Archive's
  dated captures stay the record where they exist.
- Sites are the serving members' (FEC first, hand-kept list for the rest). New members sworn in Jan 3
  aren't covered yet; that is a follow-up once the roster switches.

## Promises: statements read from saved campaign pages — 2026-12-14

- A statement is one paragraph, list item, heading, quote or table cell on a saved page, in the page's
  own words with only spacing tidied, so a promise is always quoted exactly, never paraphrased.
- Menus, headers, footers, forms, buttons and scripts are skipped, and so are blocks under six words (link
  labels, buttons). Text repeated across a site's pages (a footer line, a sign-up pitch) is kept once.
- Each statement keeps its page's address, the page's SHA-256 and when it was saved. Its ID is the SHA-256
  of the candidate and the exact text, so the same words keep one ID from night to night.
- Read from our live-site copies first; the Archive's captures are lists of saved copies, not page text,
  so reading them is a later step. The shared `statements` table (step 5 plan, Task 9) is built from this
  once the promise finder needs it.

## Promises: the finder's reading list — 2026-12-14

- The promise finder reads first the statements that name a bill by number (H.R. or S., as a published
  rule in `promise_candidates`), since a specific promise names a bill and a side (step 5 plan, Task 14).
- A number preceded by a letter or a dot isn't read as a bill, so "U.S. 2026" isn't a Senate bill.
- Whether each statement is a promise, which Congress's bill it means and which side it takes is read
  twice, separately, and goes to the blind review queue as a `statement` item (Craig, Dec 14, 2026: "Do it
  and merge all on green"). Statements that take a side on what a bill does without naming it come later.

## Promises: when a promise-to-bill match skips review — 2026-12-14

- A match skips Craig's blind review only when the statement names the bill exactly (its number or exact
  short title) and two separate AI reads pick the same side. Everything else goes to the review queue
  (Craig, Dec 14, 2026: "Number or title, two reads agree").
- Why not the AI's own confidence score: self-reported confidence runs high (Xiong et al., ICLR 2024).
- Known risk: two reads can share one misread, such as opposing a bill "as written" and backing the final
  version.
- Donor-to-bloc matching is published rules, not AI, so it is unchanged.
- A match that skipped review stays public and disputable: it is labeled "two AI reads agreed", has a
  dispute link, and counts until Craig rules; a dispute goes to the front of his queue (Craig, Dec 14,
  2026: "Yes, labeled, dispute to queue").

## Promises: promises and stated positions, kept apart — 2026-12-15

- A statement that backs a specific bill or policy without saying "will" ("supports the John Lewis Voting
  Rights Act") is a stated position. It is approved in the review queue like a promise, since a vote can
  check it the same way (Craig, Dec 15, 2026: "Count positions too").
- Promises and stated positions show apart: only promises count toward "kept X of Y"; stated positions get
  their own dashed list, as challengers' do (Dec 6 design). Each AI read labels an item promise or
  position, and Craig still only approves or rejects, so the review page doesn't change (Craig, Dec 15,
  2026: "Separate, AI tags each"). Why: promise trackers such as PolitiFact's count only explicit pledges,
  and Vote Smart keeps stated positions as their own record. Known cost: a member who rarely says "will"
  has a thin kept-promises line.
- Still neither: past work ("secured funding", "voted to") and broad goals no vote can test ("always back
  law enforcement", "lower costs").
- Done (Dec 15, 2026): the reading instructions are in `rules/reads/statements.md`, and each proposal
  carries `statement_kind` (`promise` or `position`), which `reviewed_matches` keeps. An item is a promise
  only when both reads call it one; a split makes it a position, since counting a stance as a broken
  promise is the worse mistake. The label isn't part of a call, so relabeling an item doesn't send it back
  to the queue, and the review page doesn't show it.
- The 275 items already proposed were read twice for the label: 220 promises and 55 positions. The reads
  agreed on 267 (220 promise, 47 position); the 8 splits are positions. Both named-bill items (the FairTax
  and background-checks bills) are positions: the pages back the bills without pledging a vote.

## Promises: spot checks in place of reviewing every confident match — 2026-12-15

- Only low-confidence proposals always wait in the blind review queue. A promise that names no bill, which
  two separate AI reads both called a promise (`no_bill_named`), is a confident item; a random share of each
  night's confident items waits as a spot check and the rest are held (Craig, Dec 15, 2026: "Low only + spot
  check"). Everything else, including one-read promises and bill-named matches whose Congress is a guess,
  still waits.
- The first night's 211 get a bigger sample, 1 in 5, about 40 (Craig, Dec 15, 2026: "Check a sample
  first"); later nights get 1 in 10, at least one a night. The pick is by the item ID's hash, so it doesn't
  change from night to night. Calls already made count as checks.
- Once every spot check of a night is decided and none of that night's confident items was rejected, the
  held ones skip review and publish labeled "two AI reads agreed" (`reviewed_matches.basis`). One rejection
  sends all of that night's held items to the queue. The rule is `rules/models/review/review_routing.sql`.
- Why: Craig approved all 17 he reviewed first, which is promising but too few to trust 211 alone. Known
  risk: a misread both reads share can pass a spot check and publish; the label and the planned dispute
  link (Dec 14 entry) are the backstop. No screen shows promises yet, so nothing publishes until one does.
- An approval needs no reason (the review page's reason is optional), so `reviewed_matches.reason` is no
  longer required; the first 17 approvals had none and would have failed the nightly's tests.

## Promises: statements with no bill number — 2026-12-15

- The finder's second reading list is the statements that commit the speaker to something ahead ("will",
  "won't", "I'll", "pledge", "vow", "committed to", "going to") and name no bill by number
  (`promise_candidates_no_bill`, a published rule). Craig picked this next (Dec 15, 2026: "No bill number").
- The words only make the list; two separate reads decide whether each is a promise and which side it takes
  on what. Every promise found this way goes to the blind review queue as pending, with no bill key; none
  skips review, since the skip rule needs a bill named exactly.
- A statement already on the bill-number list stays off this one, so nothing is read twice.
- First run (Dec 15, 2026): 999 statements from 163 members made the list. Two separate reads agreed on 211
  promises from 87 members, and those go to the queue as `statement` items with match type `no_bill_named`,
  no bill key and no side; each read's wording of what was promised is in the reasoning. 62 more were called
  a promise by one read only and are held back; whether they join the queue is open for Craig. None of the
  999 was a pledge about the speaker's own campaign money.
- The site's address goes in each item's redact list, so the source link stays hidden even when the
  statement never names the speaker.
- The 62 that only one read called a promise (37 members) go to the queue too, as pending (Craig, Dec 15,
  2026: "Review the 62"). They carry match type `no_bill_one_read`, which the review page labels "One AI
  read only", and they sit after every other item. The reasoning gives the promise as that read worded it
  and what the other read called it instead (too general to check, or not a promise).

## Promises: first finder run — 2026-12-14

- Two separate AI reads went through the 207 statement-bill pairs from the finder's reading list
  (190 statements, 14 members). They agreed on every one: 2 promises, 200 claims about the member's own
  record ("cosponsored H.R. 404"), 4 neither.
- The 2 promises go to the blind review queue as rows in `rules/seeds/review_proposals.csv`. Neither page
  is dated, so the Congress in each bill key is a guess the reasoning says to check; that keeps both out of
  the skip-review rule above.
- Record claims are not promises, so they are not proposed. Whether they belong in the queue as stated
  positions to check against the real votes is open for Craig.
- Known gap: the reading list keeps "H.R.25" and "H.R. 25" as two rows; the proposals dedupe by bill key.

## Hidden dev index at /dev — 2026-12-15

- Holding the wordmark for 2 seconds on any app page opens /dev, a hidden index of the pages used while
  building (Craig, Dec 15, 2026: "Build it", on the sketch). A normal tap still goes home; moving the finger
  cancels, and the wordmark has no text select or link callout on a hold.
- Hidden, not locked: out of the nav, noindex, and nothing private on it.
- A page lists itself with one `// @dev Area | Link text | Note` line in its frontmatter, so new dev pages
  show up without editing the index. Learn toys come from the course steps, one link per toy at
  `/learn#step-N`, which opens the course up to that step.
- "Last nightly run" pass or fail is left out for now: the static build has no run status to read. It needs
  the nightly pipeline to publish one first.

## Campaign sites that don't load — 2026-12-15

- Every page the live crawler skips now logs why (PR 219). On Dec 15's dry run, 75 of 392 sites failed:
  31 redirected to another site, 15 refused us (403), 13 had dead addresses, and the rest were 404s,
  timeouts and certificate problems.
- Craig, Dec 15, 2026: "F, B and G".
  - F: a home page that redirects to another site is followed only when the new address holds the
    member's last name, or is their first name or nickname alone or followed by "for" (teamronny.com,
    eliforarizona.com). Donation hosts and .gov sites never count, and lapsed domains now selling
    something else are left alone. The risk: a name match could let in a site someone else runs.
  - B: a bare address that doesn't answer is tried with www; when neither answers, the Internet
    Archive's copies nearest the member's last election day are saved. Their served address is the
    copy's Archive address, so a statement read from one links to the dated copy.
  - G: the Archive's capture index is asked only for home and issues pages, two sites at a time.
- Not picked: browser-like headers for the 403 sites (we keep identifying as a crawler), a longer
  timeout, and older encryption.

## Outside spending with no candidate ID is placed by name and race — 2026-12-15

- Craig, Dec 15: "Place outside spending". About 4,300 of this cycle's itemized independent expenditures name no
  candidate ID, so no Clean mark could count them, which can make a member look cleaner than they are.
- A row with no ID is placed when exactly one of this cycle's House or Senate candidates runs in the race the spender
  filed (office, state, and district for the House) under the same last name, with the same first initial when both
  names give one. `outside_spending.candidate_matched_by` says `filed` or `name and race`, so every placement shows
  its rule and can be disputed.
- Anything less sure stays out and is listed in `outside_spending_unplaced` with its reason and the name and race
  the spender filed. Presidential and other offices stay unplaced.
- The risk: two candidates in one race with the same last name and initial stay unplaced, and a misspelled name
  stays unplaced; a spender who filed the wrong district could be placed on the wrong candidate's race only if that
  race has a candidate with the same last name and initial.

## Build warnings: quiet the noise, name what's unmatched — 2026-12-15

- Craig asked to clear the build noise and name the 4 unmatched winners. The nightly now prints
  `race_results_unmatched_winners` in its log, because the warn test only gives a count. The first run named them:
  Linda Sánchez, Nanette Barragán, Carlos Giménez and Ben Ray Luján. Every one has an accent FEC's file drops, so the
  winner matcher now compares names without accents.
- The rules package's seeds each list only their own column types (same types as before), and dbt looks up a package's
  refs in the package first (`require_ref_searches_node_package_before_root`). Both warned on every run and changed
  nothing.
- GitHub actions move to their Node 24 versions (checkout v5, setup-python v6, setup-node v5, cache v5,
  upload-artifact v5) before GitHub drops Node 20.
- The two data warnings (outside spending no member can count, unmatched winners) stay as warnings: they're real and
  never block a night.
- Fixed with them: a dry run that reuses master's build (PR 218) failed with "no comparison manifest", because dbt
  reads a relative `--state` path from the project folder, not the repo root. The path is now absolute.

## Faster code checks, numbered workflows — 2026-12-15

- Craig picked all three test speedups: split into parallel jobs, narrow each test's build, small cleanups.
- Pytest runs as three parallel jobs, `tests (1 of 3)` to `tests (3 of 3)`, and `python-gate` waits on all three.
  `pipeline/tests/sharding.py` gives whole files to one job (a module's shared dbt build runs once), heaviest first,
  by the seconds in `pipeline/tests/shard_weights.json` (one full local run, Dec 15). A new file counts as one second
  until the weights are refreshed. Written in the repo instead of pytest-split, which this session couldn't install.
- Each test worker installs the dbt packages once and links them into later builds, instead of running `dbt deps`
  (about 2 s, under a lock) before every build.
- Tests that build their own changed copy of the data (review, totals, votes, seats, blocs and six more) build only
  the tables they read and what feeds them (`build(..., select=READS)`, dbt's `--select +model` with cautious test
  selection), plus every check the file expects to fail, named in READS, so a test that proves a check blocks the
  build still runs that check. The full fixture build and the nightly still run every check. The screens test keeps
  a full build because it checks every screen. A full local run went from about 9.3 to 5.4 minutes.
- One duplicate dropped: the house and screens tests both built the same blank-FEC-fields data; the screens test now
  also checks what the house test did (the build passes and the blanks stay null).
- Craig asked to put the workflows in order and picked "Number by run order". GitHub lists them by name, so each name
  starts with its place: 01 Nightly: crawl campaign sites, 02 Nightly: copy review calls (06:30 UTC, before the
  pipeline), 03 Nightly: build and publish data, 04 Daily: refresh FEC files, 05 Weekly: refresh PAC gifts,
  06 Monthly: closed cycles, 07 On results change: match review, 08 PR and merge: code checks, 09 PR and merge: site
  build, 10 PR closed: cleanup, 11 Manual: ask box eval. Old names, for searching past runs: data.nightly.crawls,
  data.nightly.review-calls, data.nightly.pipeline, data.daily.refresh-fec, data.weekly.refresh-pas2,
  data.monthly.closed-cycles, data.change.match-review, code.push.checks, site.push.build, pr.closed.cleanup,
  site.manual.ask-eval. Files keep their names, so links and schedules don't change.

## Member profile, slice 1 — 2026-12-15

- Craig approved the profile design ("Looks right", Dec 15): `docs/superpowers/specs/2026-12-15-member-profile-design.md`.
  Plan: `docs/superpowers/plans/2026-12-15-member-profile-slice-1.md`.
- Each seated member gets `profiles/<candidate_id>.json` (`profile_screens`). Funders are committees only, since only
  an organization can lobby; people who gave stay on the member page. Memos left out, refunds netted, a funder netted
  to zero or less is left out, as on the member page.
- Under each funder: the member's votes on the bills its sponsor lobbied on (`bill_lobbying`). Only votes on the bill
  itself count (passage, concur, conference report, veto override); amendment votes are left out, since the funder
  lobbied on the bill. `lobbied_bill_count` counts every bill it lobbied on, voted on or not.
- No "voted their way X of Y" tally yet: a lobbying filing says a client lobbied on a bill, never for or against, so
  which way a funder wanted is not in data the pipeline holds. The tally needs a new source for funders' positions.
- Promises and positions stay out of funder rows until promises publish (none does yet).
- Challenger: a candidate filed for the member's seat in its next election (FEC candidate file, current cycle). The
  next election is the first one whose day (the Tuesday after the first Monday in November) has not passed: every
  even year for the House; for the Senate, class 1 in 2030, class 2 in 2032, class 3 in 2028, and every six years on.
  With several, the one who raised the most is shown and the rest are counted. A special election for a Senate seat
  is not caught by this rule (Claude's call, flagged).
- Names that open the profile: the dots and lists of seated members (Explore, the bloc sheet) and "Their full record"
  on the verdict. Lists of candidates in general (a donor's recipients, ask box answers) still open the member page,
  since profiles are published only for seated members. A sitting member's page links to their profile.
- Funder rows say "Voted on N of the M bills it lobbied on" (Craig, Dec 15). "Voted their way X of Y" waits for each
  funder's side on a bill, taken from the funders' own letters (votes plan, PR 31, choice 8 and challengers plan,
  PR 33, choice 1); lobbying filings never say a side.

## Member profile lands on the member alone — 2026-12-15

- Craig: the profile should be "more about the candidate overall", with the challenger comparison behind a toggle, not
  the landing view. He picked "Overview, then sections". Spec updated (Landing view).
- Toggle: two tabs, "Profile" (default) and "Compare with challenger". Compare shows the slice 1 side-by-side view.
  Before a challenger files the tabs are hidden and one line says none has filed yet, since a compare tab with no one
  to compare leads nowhere (Claude's call).
- Overview numbers shown, each only when its file loads: Raised (itemized gifts from people plus committee gifts, as
  Explore counts a seat's money, from `members/<id>.json`) and Key votes cast (positions other than "did not vote" on
  the counted roll calls in `member-votes/<id>.json`).
- Left out until real data exists, with no empty placeholder: portrait, badge strip, promises kept, committees,
  endorsements, and the promises and positions section (none publish yet). Breaks with party is left out too: per-party
  tallies are published only for the 25 newest roll calls per chamber (`votes.json`), not for the counted roll calls,
  so the count would need a pipeline change. Term years are left out of the header: the pipeline holds only whether a
  member is the incumbent.
- Votes section: the member's counted roll calls (passage, amendments, conference reports, veto overrides) in this
  Congress and the last, newest first, ten then "Show all". Amendments are named by their purpose. Each links its
  roll call file. This PR is site-only, so no pipeline dry run.

## Member profile: the written summary — 2026-12-15

- Each profile opens with a short summary of who the member is, built from their record (Craig, Dec 15: "I want a
  nice narrative summary for each member"). Sketch posted in the task thread; Craig picked how it is written:
  "I write it, nightly checks it", over rules-written sentences, a nightly paid AI rewrite, or rules that lead
  with what stands out. The repo holds no AI key, so a nightly AI rewrite would need one and cost money each night.
- `profile_facts` (rules) lists what a summary may state: money raised and the share from committees, how many
  committees gave and how many of their sponsors lobbied, the top funder, what it gave, how many bills its sponsor
  lobbied on and how many of those the member voted on, votes cast in this Congress and the last, and corporate PAC
  and AIPAC money kept this term under the clean rule. Money is said as $2.1 million, to the nearest thousand from
  $100,000 up, and in whole dollars below; each chip opens to the exact figure.
- How many of the top funder's bills the member voted on is stated only for a member with roll calls on record, so
  a newcomer is never said to have voted on 0.
- First pass, Dec 15: 654 members, 1,844 sentences written, 1,823 kept by the checker. The 21 dropped were a
  "lobbied Congress" phrase without "on a bill" (and the "Its sponsor" sentence after it) and one "1 bill / 1 of
  them" wording slip; they are left out until the next pass, not rewritten.
  The dry run then hid 36 sentences whose money was a whole $500 that the reads had rounded down and the build
  rounds up; those 37 chips were set to the build's value, which is what the nightly check is for.
- Two separate AI reads write it: one writes from the facts, one checks each sentence; only agreed sentences go
  into `rules/seeds/profile_summaries.csv`. Instructions: `rules/reads/profile_summaries.md`. Labeled "AI-written,
  two AI reads agreed" with the date it was written.
- Nightly check (`profile_summary_claims`): a claim is written `[chip text](fact_id)` and holds while its chip
  text still contains the fact's shown value. A sentence shows only while every claim in it holds, so a moved
  figure or a new top funder hides the sentence until it is written again. The nightly log counts the hidden ones.
- Chips work as on the verdict receipt: closed by default, the arrow turns when open, the record unfolds under the
  sentence, with a link to the filings page or the section below.

### Member summary v2 (Dec 16, 2026)

- Craig on v1: "I'm not seeing any true insights." His picks for v2: "All three" (party breaks, votes by topic
  with money beside them, ranks against peers), and money "Side by side, \"notably\"": money sits beside votes and
  no sentence says it caused them.
- A party break: a yes or no on a bill as a whole (passage, concurrence, conference report, veto override) in this
  Congress or the last, where most of the rest of the member's party voted the other way. Only parties with more than
  10 members voting count, and only votes in the chamber of the member's newest seat with votes, so a member who
  moved chambers is compared like for like.
- Ranks read "more than N in 100": N is the share of the group below the member, so the top member reads 99, never
  100. Break ranks are within the member's party in their chamber, among members with 100 or more counted votes.
  Money ranks are within the chamber, from corporate PAC and AIPAC money kept this term under the clean rule.
- The notable break is the one where the rest of the party was most united, newest first on ties.
- A topic is a Congress.gov policy area with 10 or more of the member's counted votes and a yes share at least 20
  points from the rest of their party's; the two widest gaps are kept. Its funders are committees whose sponsor
  lobbied on any bill in that area, never said to have lobbied for a side.
- Second pass, Dec 16: 525 members (House and Senate) written, 1,727 sentences; the checker read kept all of them.
  Counting only own-chamber votes then moved ranks: 390 rank chips were set to the new value, and 29 sentences
  whose fact went away or changed were dropped (members who moved chambers, or left Congress). Members left with
  fewer than 2 v2 sentences keep their v1 sentences; 515 members carry v2.
- Later parts (Craig, Dec 16): a Voteview DW-NOMINATE left-to-right dot; democracy test (Levitsky and Ziblatt's 4
  signs) and fascism test (Stanley's 10 tactics) with published evidence and the same test for every party; caucus
  and endorsement markers. Thresholds for labels are Craig's to set before they go live. Known gap: no bill is tagged
  with which side of an issue a vote takes.

### Member summary v2, part 2: the Voteview dot (Dec 16, 2026)

- Craig picked "3. Two axes": left to right across, and democratic to authoritarian up and down. Up and down stays
  dashed and empty until the democracy test (part 3) ships, so the dot sits on the middle line and claims nothing
  about it.
- Left to right is Voteview's DW-NOMINATE first dimension (-1 left, +1 right), from its member files for this
  Congress and the last (`pipeline/ideology/voteview.py`, fetched nightly as `voteview`). A profile takes the newest
  Congress Voteview scored the member in, in the chamber they sit in now; a member with no score shows no chart.
- The y-axis labels read "Democratic" and "Authoritarian" in full: the sketch's "Dem." could be read as Democrat.
- Money windows, after Craig doubted Ossoff's $250 (Dec 16): "this term" read as if it meant the member's whole time
  in office. Corporate PAC and AIPAC money count from the race that won the member's current term, so summaries and
  chips now name the years, e.g. "in 2025-26" for a senator just reelected, "in 2021-26" for one elected in 2020.
  Raised totals are this cycle's filings (2025-26). FEC shows AIPAC's PAC sent Ossoff nothing in 2021-26, earmarks
  included: it reports each earmark it forwards as its own disbursement ("EARMARK OF ...").

### Member profile: the pro-Israel PACs box (Dec 16, 2026)

- Craig picked "Own box" (a box under the key numbers, not a line in the summary) and "Self-described, each named":
  a PAC is listed when its own words call it pro-Israel, and each PAC gets its own row. The list is public
  (`rules/seeds/pro_israel_pacs.csv`), with the quote, where it was read and the date.
- Listed: AIPAC PAC, United Democracy Project, NORPAC, JStreetPAC, J Street Action Fund, DMFI PAC, Pro-Israel
  America PAC. Left out: JACPAC (its own words name "strong US-Israel relations" among five issues, never
  "pro-Israel"), RJC PAC (doesn't describe itself as pro-Israel), To Protect Our Heritage and USI PAC (no words of
  their own found). Two quotes (J Street Action Fund, Pro-Israel America) were not checked word for word, and UDP's
  quote is AIPAC's words about it; the seed's note column says so.
- Money is counted exactly as the Clean rule counts AIPAC: gifts plus earmarks the member kept in the current window,
  net of refunds (oldest gifts repaid first), and outside spending to help them (for them, or against their strongest
  opponent). Shared macros (`rules/macros/money_windows.sql`) keep the window and opponent logic in one place, and a
  test checks the box's AIPAC figure equals `clean_marks.aipac_kept_cents`.
- Every profile with money shows AIPAC PAC, even at $0, so its absence reads as a fact. Other PACs show only when
  they gave or spent. The box states amounts beside each name and no motive.

### Member profile: funder lists count earmarks (Dec 16, 2026)

Craig, on why JStreetPAC showed $19,969 in the funder list and $284,089 in the pro-Israel box: "Count earmarks".
Both funder lists on the profile (This campaign and All cycles) now count a donor's gift earmarked through a
committee (FEC 15E, as the member's committee filed it) as that committee's, the way the clean rule counts AIPAC's.

- ActBlue and WinRed (named_committees) are left out: they only process donors' payments, so counting them would
  put a payment platform at the top of nearly every member's list.
- A committee's own pas2 filing whose memo says earmark is left out, so a gift both sides filed counts once.
- Each passed-on gift reads "passed on from a donor" in the gift list.
- Not changed: profile_facts (the summary's funder count and top funder) still counts direct gifts only, so
  summary sentences written against it keep holding. Rewriting those sentences on the new count is a follow-up.
- Open: Democracy Engine passes on many earmarks and is now counted as their funder; Craig asked (Dec 7) to explore
  it later.

## Donor-bloc colors stay off party red and blue (Dec 17)
- Craig (Dec 17): "Swap out red and blue", then "Recolor both". Red and blue mean party and verdict on the profile,
  so no bloc uses them: party establishment is violet, Trump-aligned PACs are brown.
- Conservative movement groups move from pale pink to plum, because pink and doctors' teal looked almost the same to
  readers with red-green color blindness. Checked with a palette validator: every pair of bloc hues clears the
  color-blind separation target in light and dark mode. Violet and plum are the closest pair for full color vision.

## Member profile E19: the data behind the new layout (Dec 17)

Craig approved profile option E19 ("Send E19 to a build", Dec 17, 3:29 PM). The layout needs facts the profile files
did not carry, so they come first, in their own pipeline PR with a real-data dry run.

- **Pro-Israel PACs, For and Against** (Craig, 11:35 AM: "Show against too"). For is unchanged. Against mirrors it:
  outside spending against the member or for their strongest opponent, plus gifts that opponent kept from the PAC this
  cycle, earmarks included, net of refunds (`pro_israel_money.against_cents`). A row shows when either side is above
  $0; AIPAC's PAC always shows. Rows sort by the larger side. PACs still never add up. Known limit: AIPAC's own issue
  ads are mostly not FEC-reported, so Against can read low.
- **Outside spending per member** (`outside_money`, new): every spender, for (for the member or against their
  strongest opponent) and against (against them or for that opponent), in the Clean window and over every cycle. The
  opponent credit uses this cycle's general-election results, as the Clean rule does. It is never money they received:
  the funding bars show it apart from what they took.
- **Party middle and spread on the left-right line**: the median DW-NOMINATE score of the member's party in the same
  chamber and Congress, and its 10th to 90th percentile. Independents get no band. Same rule for every party.
- **Portrait and "since" year**: `bioguide_id` (names the public-domain portrait in unitedstates/images) and
  `chamber_since`, the year the member's first term in their current chamber began.
- **Party split per counted roll call**: `roll-calls.json` rows carry `by_party`, each party's yea, nay, present and
  not-voting count from the vote files, so a vote row can show how the member's own party voted.

## Member profile E19: the site layout (Dec 17)

The profile page now follows E19, which Craig approved ("Send E19 to a build", Dec 17, 3:29 PM). Spec:
`/mnt/project-files/receipts/profile-review/build-spec-e19.md`.

- **Card first.** A torn receipt card holds the portrait, name, a plain meta line ("Georgia Democrat · Senator since
  2021"), the left-right ruler and the AI-written summary. "‹ Senate" or "‹ House" leads back to Explore. A portrait
  that is missing or fails to load leaves an empty frame, never a stand-in face.
- **Ruler.** One line from Left to Right: the party band (10th to 90th percentile), a tick at the party middle and the
  member's dot. The line under it says which side of the middle they sit and opens the Voteview explanation.
- **Claims are solid underlines** in mono, not chips; each opens its record in place. The summary keeps its
  "AI-written" stamp and the two-reads note.
- **Questions as headings**: "Who funds them?", "Do pro-Israel PACs back them?", "Do they vote with their party?".
- **Party color means party.** Blue, red and the independent color mark party only (dot, band, tick, Party bar, the
  vote split). Everything else is ink and grey.
- **Funding as bars per $1 from people.** People, PACs, Party and Outside groups, each measured against money from
  people ("25¢"), with a dash when people gave nothing. Outside is split: dark for them, lighter grey against their
  strongest rival. "This term" covers the current Senate (3 cycles) or House (1 cycle) term; "Lifetime" covers every
  race. Their own money is named and left out.
- **Funder rows**: name and total, then one square per bill the funder lobbied on: filled = voted on it, hollow =
  missed every vote, dash = never came to a vote they could cast. "Bills, not sides" stays in the key, since a
  lobbying filing never says which side. Squares cap at 18, then "+N". Conduits keep their tag and donor-bloc bar.
- **Pro-Israel PACs**: one row per PAC, For and Against columns, a dash for none.
- **Votes with the party split**: a strip of ticks (one per vote, oldest first, raised = against most of their party),
  a switch between "Against party" and "All", and per vote the member's chip and a bar of how their party split.
  Ties in the party count as no majority.
- **Shown before "more"**: 5 funders (the mockup showed 3; 5 fits a phone screen and covers most of the money) and 3
  votes.
- **Compare** moves behind "Compare with challenger ›" and keeps the side-by-side rows.

## Member summary ranks read as a percent (Dec 17)

- Craig, Dec 17: "Ted Cruz split more often than 81 of 100 Senate Republicans. There are not 100 senate
  republicans." "N in 100" read as a head count. Ranks now read "more than 81% of Senate Republicans": the fact's
  shown value is "81%", and its detail says "81% of Senate Republicans". The number itself is unchanged.
- The 593 written sentences that held an "N in 100" rank were rewritten in place to the same figure as a percent, so
  no sentence hides. The read prompt and checker now ask for a percent and never "N in 100".

## The House Clerk's answer for a missing roll, and a vote site that is down — 2026-12-29

- To find the newest House vote, the fetch asks for roll numbers past the end. On Dec 29 the Clerk's site served every
  real 2025 and 2026 vote asked for, but answered roll numbers that don't exist with a 500, "The vote file could not
  be read." The fetch took that for an outage, and the whole night failed (run 52554804256 and its rerun).
- That exact answer now means "no such roll". Any other server error is still an error.
- The same words could also mean the Clerk can't read its files just now, so a year that comes back with fewer votes
  than last night held is treated as the site being down, never as votes that went away.
- When the House or Senate vote site is down, last night's votes stand in, marked `reused_from` in the manifest, and
  the rest of the night publishes as usual. They stand in for one night only: a second night in a row fails, so stale
  votes never pass unseen. A refusal (a 403, say) still fails at once.
