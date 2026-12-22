# The system as built

The long-form reference: how the record gets from the filings to a
visitor's phone, as the code stands. This was README.md's Status,
Model and Keys sections until Dec 20, 2026, when README was trimmed
to setup, commands, navigation and data ownership (hygiene finding
B4). It is a reference, not a status report: where the work stands
lives in HANDOFF.md, and this file changes only when a mechanism it
describes changes. The target architecture is ARCHITECTURE.md; the
product spec is SPEC.md; the decision log is docs/decisions.md.

## The record as it stands

The site is live at https://receipts-v2.pages.dev . Its home page is
the new app's two front doors (cut over Dec 9, 2026; the app's other
pages are still under /receipts/app/), with a nav to the older pages.
Those are the receipt front page, now at /receipt (the five most
paid off candidates of the 2026 cycle, itemized), a candidates page (spotlights and the
full roster, each candidate marked for AIPAC, United Democracy
Project, and corporate PAC money), a results page (every
candidate who took tracked money or benefited from tracked
spending against an opponent, ranked by total benefit and
graded against the general election and the loaded primaries),
a data sources page, and a methodology page. The site is built with Astro under site/
from JSON files in docs/, exported from the pinned data, and
deploys on every push to master.

A clickable prototype of every flow in SPEC.md is at
https://receipts-v2.pages.dev/prototype/ (site/public/prototype/).
It uses fake names and placeholder figures, says so on every
screen, and asks search engines not to index it. It demos the
flows and is not a source for any figure. It wears the decided
look (receipt slips, plain ledgers, light and dark modes); see
"Look and feel" in SPEC.md.

The 2026 pins live under data/fec/2026/ (the committee master,
the candidate master, the candidate-committee linkage, pas2,
the committee money for and against candidates, the itemized
independent expenditures, the candidate summaries, the
committee-to-committee transactions, the operating
expenditures, the individual contributions, the
electioneering communications, the communication costs, the
committee summary for PACs and parties, and the leadership
PAC sponsor index) and
data/results/2026/ (the general results from Call the Map;
Michigan's primary from OpenElections). The three largest
files (individual contributions, committee-to-committee
transactions, operating expenditures) exceed GitHub's file
limit and are held on the build machine; their SOURCE.md
notes, with row counts and checksums, are committed in their
place. Workflows refresh the
masters, the candidate summaries and the general results daily
and pas2 weekly on
Mondays; a refresh can
also be run by hand (python3 -m fec.refresh cm 2026, or
python3 -m results.refresh 2026 for the results). Results
join to the roster through the matcher; its design lives in
MATCHER.md.

The Python code (the fec, results and exporters packages
and their tests) lives under pipeline/. Commands still run
from the repo root once it is installed with
pip install -e '.[dev,pipeline]'.

Beside the exporters, a nightly pipeline ("03 Nightly: build and publish data"
in Actions) builds House and Senate money for the 2026 cycle.
python3 -m fec.fetch_raw fetches the raw FEC files with a
checksum manifest, keeping each zip as FEC served it, and Call
the Map's races file with its own manifest, failing the run when
the races file's SHA-256 isn't the one Call the Map lists, and
the @unitedstates congress-legislators roster of members now
serving (public domain), staged one row per member term, and
the House Clerk's 25 newest roll calls of the year (one XML file
each, read by pipeline/votes/), staged as one row per roll call
and one per member's position. A roll call whose members don't
add up to the totals its file prints blocks the publish. This is
the votes step's first slice; votes.json feeds a hidden preview
page, /receipts/votes, linked from the footer.
Every pipeline run prints a preview of each published table (row count, columns and types, three rows) in its log and on the run page (`python3 -m publish.preview`).
The archive also holds roll_calls (every roll call since the 115th
Congress, with the swipe rule's kind and bill key from
rules/models/votes) and votes (each member's position on the
counted ones), bills (each bill a roll call names, built from the
vote files themselves, so every roll call's bill key resolves in
every Congress on file) and bill_details (each fetched bill's
GovInfo Bill Status record: titles, CRS summary, sponsor and
latest action). bills, bill_details and roll_calls are loaded
into D1 for the ask box; votes is not.
It also holds amendments, each amendment a counted roll call
voted on, keyed like a bill (119-s-2360): a roll call on an
amendment carries its amendment_key, and a Senate amendment vote
now carries the bill key of the bill it amends.
A redesign of this corner is approved and written up in
BILLS_MODEL.md: bills split into identity and details, votes
published whole, amendments as a table of their own. Steps 1
(amendments) and 2 (the bills split, with the D1 load) are
built; whole votes is not.
/learn is the Learn prototype ported to the site (Dec 14, 2026;
docs/decisions.md): one scroll with a pinned picture, seven
chapters and seven levels, every step's words readable without
JavaScript, "Jump to" links and progress saved on the device.
Every toy is ported, each a React island: Push a bill, Find your
rep, Be the Speaker, Whip the votes, Be the member, Follow a
dollar, Read the floor, the level 2-7 choices, Level 4 motions,
Run for the seat, Follow the money, deeper, Pass a budget, The
veto fight, Who handles it?, Weigh a reform. Wired to the record
(votes.json): the closest published roll call where members
broke ranks; how often each party votes with its own majority;
and the newest roll call on each Level 4 floor motion. Every
other real-world part carries a PLACEHOLDER label.
READ_THE_FLOOR.md specifies the Learn hub (Door 3, added to
SPEC.md Dec 9, 2026): progressive ladders for the floor,
elections, and the money, plus the roll-call decoder and the
procedural record whole votes will feed. Its build step 1,
the static skeleton, is built: the hub at /receipts/app/learn,
a Start Here intro page in front of the tracks (three layers,
three jobs at each, then the federal layer), the Floor track
with the shared levels, both chamber paths, and the glossary,
with the Elections and Money tracks present as labeled
outlines. The Floor track is presented in three layered
passes: the simple road, how each chamber shapes a bill, and
rules and workarounds. The Floor track is complete: level text
deepens as the ladder climbs, four try-its check Levels 4, 6,
and 7 against real roll calls (H.R. 1's path through both
chambers on the House side; the Senate's 55-45 failed cloture
vote on the funding bill, October 1, 2025, on the Senate
side), the page remembers the furthest level a visitor
reached, and Level 8 ends with doors out to the record. The
decoder, the Floor Story, and the Procedural Record are not
built yet.
Craig's related call, Dec 9, 2026: bills and roll_calls
will load into D1 for the ask box; votes will not.
A values-weighted verdict is approved and written up in
VERDICT.md: the score blends a votes factor (passage, plus
procedural votes under gates, tiers and caps) with a funding
factor, weighted by dials the visitor sets. Not yet built;
its first build step is whole votes (step 3 above).
A plain-English layer for the swipe and verdict bills is
designed and written up in PLAIN_ENGLISH.md: a labeled
rendering under the official title, generated at pipeline
time from official sources only, with a main-pieces list
for massive bills and a President-and-blocs statements
section for massive, closely contested ones. Built for
ordinary and massive bills; the statements section is not
built — no source pipeline for it exists yet.
Two screen files carry them to the app: roll-calls.json, the
counted roll calls of the sitting Congress and the one before, and
member-votes/<candidate id>.json, each seated member's positions
on them by roll key.
lda_filings fetches lobbying filings (LD-2) from lda.gov, one zip
per quarter from 2025 on, with the LDA_API_KEY secret: about 6,500
requests the first time, then only filings posted since the last
night. stg_lda__activities reads them, one row per lobbying
activity, registrations left out, an amendment standing in for the
report it amends. bill_mentions (rules/models/lobbying) says which
filings name which bills, by printed number or exact short title;
client_funders ties a lobbying client to a PAC it sponsors, and
bill_lobbying says which funders lobbied on which bills.
swipe_bills ranks the bills a visitor swipes (a bill keeps one
amendment card, its closest vote), and verdict.json
carries the ranked cards to the app, each with its bill's titles,
its counted votes, how each money group's members voted on them
(AIPAC, corporate PACs, other money, nothing filed: the funding
story's groups, from what each member's own campaign took) and the
funders who lobbied on it, with a link to each filing on lda.gov
and the day the filings were fetched.
Before each FEC download the fetch asks FEC for the file's
Last-Modified date and size. When both match what the newest
night's manifest in R2 recorded, that night's stored copy is
restored from raw/ instead, its checksums checked, and the log
lists the files skipped. A file FEC gives no date or size for,
or whose copy has expired or fails its checksum, is downloaded.
FEC's older cycles feed the career marks: a monthly workflow
("06 Monthly: closed cycles") fetches the committee files
(candidate and committee masters, linkages and pas2) for every
cycle back to 1980 (linkages to 2000) with python3 -m
fec.closed_cycles. It also fetches the individual-gift files for
2022 and 2024, where gifts earmarked through AIPAC are filed,
keeping only the rows that name another committee (earmarks,
conduit passes, gifts from PACs) and leaving out plain individual
gifts and ActBlue and WinRed traffic, and the committee-to-committee
files back to 1980, keeping only committees' refunds to other
committees (22Z), so a PAC's gift a candidate sent back can be
excused. The nightly fetch keeps 2026's committee-to-committee file
the same way (fec.kept_rows). python3 -m publish closed
stores each zip
once by checksum under closed/ in R2, outside raw/'s seven-day
rule. Each night python3 -m publish restore-closed puts them
beside 2026's, checking every file against that month's
manifest. A PR's dry run reuses the older cycles restored
earlier that day (GitHub's Actions cache, one key per day and
per version of the fetch code); a scheduled run always restores. dbt on DuckDB (pipeline/dbt/) stages every cycle it
finds, each row keeping its cycle, and writes Parquet tables
from the current cycle: candidates with the names the
site shows, their committees, their contributions with FEC
source IDs, filing numbers and contributor cities, member
totals, donor blocs, bloc money by candidate, and outside
spending: independent expenditures for or against each
candidate, from FEC's itemized file as last amended for 2026
and from pas2's 24E and 24A rows for older cycles, with party
committees marked. Itemized rows that name no candidate ID are
left out and listed in the nightly log, and each spender's
total is compared with its pas2 rows (a mark, not a block). Every money
table carries an office column (H or S). A senator not up this
cycle keeps the money their committee raises now, through the
linkage's FEC election year. The published tables'
schema is the dataclasses in pipeline/model/published.py; the
dbt contracts are generated from them. The screen files the
site will load are dataclasses in pipeline/model/screens.py,
and site/src/lib/screens.generated.ts is generated from them.
dbt builds those files too (pipeline/dbt/models/screens/): a
member file per House or Senate candidate, evidence ledger pages of up
to 1,000 rows per filing, a file per donor committee, and the
funding story's money steps; every file passes the publish
check in the dbt tests. When a check fails, the run log prints
the rows it caught, and for a candidate the line FEC filed
(python3 -m publish.failures). The publish package (pipeline/publish/)
reads those files, checks each one again (except a file the
last snapshot published at the same path with the same bytes,
when that snapshot's root records the same check), writes it in
canonical JSON named by its SHA-256, and plans a dated snapshot: the files
and index shards the last snapshot lacked, and a root that names
them. It writes a snapshot create-once (files and shards first,
then the root, then latest.json), to the R2 bucket or to a local
folder for dry runs. python3 -m publish raw stores each FEC
download once by checksum plus the night's manifest, archive
stores the published Parquet under the snapshot's ID (a table that
built empty is stored empty: dbt-duckdb writes one all-null row for
an empty table, and the archive drops that row), and screens
publishes the screen files. The bloc rules and
their seed lists live in rules/, and the Python reads the same
seeds. Three checks fail the build and stop the publish: each
House committee's itemized individual money, summed from the
filed rows, must equal FEC's committee summary; every source
ID must be unique and not null; and no donor may sit in two
blocs unless rules/seeds/bloc_overlaps_allowed.csv lists the
pair. Each night the raw downloads go to the R2 bucket
receipts-data first, even if a check later fails; a green run
then archives the Parquet and publishes a dated screen-file
snapshot there. Running the workflow by hand with dry_run
writes the same layout to a folder attached to the run as
bucket.tar.gz instead, and every PR that changes pipeline/,
rules/, pyproject.toml or the workflow gets that dry run on
real FEC data before merge; a PR's run attaches the folder only
when it fails.
A PR that leaves pipeline/fec/, pipeline/votes/, pipeline/lobbying/
and the workflow alone skips the fetch: python3 -m publish restore-night puts back
last night's stored downloads, so its dry run reads that night's
data. If that night can't be restored in full, the run fetches. A
hand-run dry run does the same with reuse_night; scheduled runs
always fetch.
A hand run can also set lda_sample_pages (say 4) to fetch only that
many pages of each quarter of lobbying filings, for a quick preview
of the bills data. Each sample quarter is stored with a sample.json
mark, and the next run fetches those quarters whole.
A Pages Function (site/functions/data/) serves the bucket
read-only at /data/latest and /data/<snapshot>/<path>. Hidden
pages read it, each
noindex and linked only from the home page footer's previews
(rel="nofollow") until public launch:
/receipts/member?id=<candidate ID> shows a House or Senate candidate's
money, marks, both FILED THRU dates and evidence ledger, with a
share link pinned to the snapshot shown; /receipts/preview shows
the election calls and the 119th roster; and /receipts/congress
draws the House and Senate of the 119th and 120th Congresses seat
by seat, shaded by party, Clean or Career Clean, with a list of
every seat. /receipts/app/* is the new app,
built on the same snapshot; its home page is now /, with the
two front doors (every app page has a Theme switch in its footer: match the phone, light or dark, kept in the browser; /receipts/app/method, "How we know", explains the match score, the stamp cut-offs, the money and the vote rules, with the glossary), with the total the seats raised (summed from explore.json, counting up unless reduced motion is asked for), a trust strip, and Door 2 saying how many bills a returning visitor has rated. Door 2 at /receipts/app/verdict shows the swipe
bills (a resolution disapproving a federal rule has no short title, so its card reads "Overturn the <agency>'s rule: <rule name>", built from the bill's own title; drag a card right to support, left to oppose, down to skip, with ink stamps; arrow keys and buttons work too), then a member picker and the match score as a receipt slip with a verdict stamp (EARNED IT over 85%, NOT FOR YOU under 50%, ON NOTICE between; Craig's cut-offs, Dec 9) and a Share my receipt button (a card with the verdict only, shared as text and a link to the home page) (Support matches a
yes, Oppose a no; skips and absences are left out) with one reason
per rated bill, each tapping through to an evidence page
(/receipts/app/evidence: the roll calls with their source files,
the member's vote and the lobbying filings), the member's party and seat, a money line (this
term's Clean mark and AIPAC's PAC gifts) and a Start over link.
Explore's Bills tab (/receipts/app/explore) lists the decided
bills from the swipe list with their votes, funders and money
groups; its Upcoming view lists the House's posted floor schedule
for this week and later (upcoming.json) with each bill's title,
summary and sponsor, House only and without forecasts yet, and "Who got their way?" waits for polls and each funder's
position.
Terms like PAC and money bloc in the story's captions open a plain-language definition in a bottom sheet. On Explore, "Who took from" opens AIPAC or Corporate PACs in the sheet: the members who took from it, most first, each linking to their page.
Door 1 is the funding
story at /receipts/app/story: every seat of
the 120th Congress, one dot each, lined up, seated in its chamber
and shaded by party, then the money steps and the blocs. Step 9 steps
through the ranked swipe bills (verdict.json) with each money
group's yes and no counts, and shows as "coming soon" until that
file has cards (step 7, the shared-funder groups, is labeled the same way). Step 8 has "Who took from" buttons that open AIPAC or Corporate PACs in the sheet. explore.json carries each seat of the
current Congress with this cycle's money, its blocs and both
clean marks, for the app's money steps and its filter chips,
which run in the browser. /receipts/app/explore seats both
chambers by money group, colors them by party, by Clean mark or,
for Dirty seats (not Clean), darker by their corporate PAC and
AIPAC money this cycle, and lights up the seats matching its chips (chamber, party, money
group, Clean, Dirty or People-funded: 90% or more
from individuals, small gifts in and AIPAC earmarks out); its Members tab lists those seats, most money first, each
opening its member page, and its Donors tab ranks the committees
that gave the most (donors.json, the top 500 this cycle), each
opening a hub of where its money went. /receipts/app/member?id=
shows one member's money this cycle, their ten biggest givers
by what was kept (a committee by its ID, a person by name and
city), their bloc money with each rule (AIPAC's PAC and corporate PACs
always get a row, and a bloc row opens the sheet with the givers behind it, "None" when nothing was given), a link to the
Donors tab, and the evidence ledger, loaded on request and grouped by giver (a
committee by its ID, a person by name and city; most kept first, refunds
netted), each giver opening to its gifts with FEC's own row ID, and memo
rows listed apart as not counted; its party shows as a small dot (D, R, I) beside the name; its Votes tab lists the member's
position on every counted roll call of the sitting Congress and the
one before (member-votes/ and roll-calls.json), newest first, each
linking the House Clerk's or the Senate's own file. Ledger rows show FEC image
numbers as text
until a filing link is confirmed.

The live layer (build step 4) adds D1, for the ask box. Two more
published tables feed it: member_marks, each member's Clean and
Career Clean marks as a table, and employer_gifts, each
candidate's itemized individual gifts this cycle summed by the
employer the giver filed (trimmed and upper-cased, nothing more;
a blank employer is null). pipeline/d1/schema.sql is generated
from the published dataclasses (python3 -m model.d1): one table
per published table — votes included since Craig's Dec 21, 2026
call (its roughly three million rows take about two nights of
the daily write budget for the first load, which resumes by
design) — with single individual gifts filtered out of
contributions at load time, and
an ask_ view for each, which is all the ask box may read. After
each nightly publish, python3 -m publish d1 loads the snapshot
into D1, writing only rows that changed, smallest tables first,
and stopping before 2,000,000 written rows a day (Workers Paid,
taken Dec 9, 2026, includes 50 million a month). The 2,000,000 is
the day's allowance, not each run's:
every run tallies its writes in D1 itself, so the day's runs share
it, and a run that finds it spent leaves the load for the next
day. A load that doesn't finish resumes on the next run, unless a
newer snapshot has superseded it, in which case it is abandoned;
the views show the last snapshot every table finished, so they
never mix two. A failed load warns and leaves the run green; dry
runs load a local SQLite file instead. The real load needs the
CLOUDFLARE_API_TOKEN secret and the D1_DATABASE_ID variable.

The ask box sits on /receipts/app/explore, above the tabs. POST
/api/ask (a Pages Function) asks Workers AI for one SQLite query,
and a guard passes it only if it is a single read of the ask_
views, capped at 500 rows; the answer is the records themselves,
named by their snapshot, with the query shown under "How this was
found", and the seats of any candidates in it light up. A question
the views can't answer keeps only its text, the reason, the
snapshot and the date, for 30 days, in the receipts-shared bucket.
"Share this answer" freezes an answer there; reopening the link
reruns the query on today's snapshot and names each figure that
moved. Each night the build writes ask-samples.json, eight sample
questions already answered, shown as chips that cost no AI and
offered again when the box is busy. The model is picked by a public
test set (site/ask-eval/questions.json): the "11 Manual: ask box eval"
workflow, run by hand, scores each model's queries against
reference queries on the same snapshot, cheapest model first.

The blind review queue holds the AI's proposed matches (a funder
letter, a poll question or a candidate statement matched to a
bill) until Craig rules on them. Finders add rows to
rules/seeds/review_proposals.csv and Craig's calls go in
rules/seeds/review_decisions.csv, both by pull request; only
approved proposals reach reviewed_matches, each with his reason.
The nightly build publishes review.json, and /receipts/review, an
admin page outside the app, shows it blind (speakers' names,
party-state tags and party words hidden), with buttons that copy
a ready decision row.

The incoming Congress step builds every seat of the 119th and
120th Congresses (pipeline/dbt/models/published/seats.sql): the
119th from the congress-legislators roster as of the night (or
January 2, 2027 once that has passed); the 120th from Call the
Map's winners, called or certified, with senators whose terms run
on carried over, until January 3, when the roster's sworn members
take over with no code change. Each member gets two marks from
rules/models/clean/clean_marks.sql: Clean, judged over their
current term from the election that won it, and Career Clean,
over every FEC cycle on record. A mark breaks on any corporate PAC
or AIPAC money kept (refunds excuse it), or on outside spending
for them or against their strongest opponent; party committees'
spending doesn't count. The funding story file (story/2) carries
both Congresses seat by seat with these marks and the results'
credits.

Pipeline checks (checks.yml) run on every push to master and on each commit of a PR that touches
more than the site or Markdown: ruff, mypy, pytest (including the
dbt tests, which build the pipeline on a tiny fixture world
and prove each blocking check fails the build), and a step that
reruns every exporter and fails if the committed data differs.
Tests marked local_pin read the FEC pins too large for git, so
they run on the build machine (plain pytest) and CI leaves them
out.
The site checks (site.yml: astro check, vitest, build and the
Playwright smoke tests) run on master and on PRs that touch
`site/` or `docs/`.

Ahead: primaries state by state, and the Election and Person
builds from the model below. The tier presets (Strict,
Balanced, Lenient) are unblocked: the candidate summary
reader now reads each candidate's totals, which Balanced
and Lenient judge corporate money against.
v1 (github.com/craigSochocki/the-receipts) stays live as the
reference while v2 is built.

## The model

A Person is the enduring human. Everything else is a role a
person plays in a context, held by reference, never by
inheritance: a person can hold two roles at once, and roles
end. A Candidate, as the FEC files it, is one candidacy: a
person seeking one office in one cycle. A Race is one contest
for one seat; a Result is one candidacy's finish in one race.
An Election is one election event, and a Race belongs to it:
the Election carries the dimensional facts every race in it
shares — its cycle, its stage (primary, general, runoff), its
date, its level (federal, state, or local), and its
jurisdiction, the state today and a place path below the
state when local races land, since counties, cities, and
school districts are open-ended and can never be an enum.
Stage, date, and jurisdiction are stated once, on the
Election; party stays on the Race, because one primary event
holds both parties' contests. On the results side, office
and district are labels carried from the source, not a
closed enum: local offices and districts are open-ended too.
Ballot measures, when they arrive, are a sibling of Result,
not a Result: a measure has an outcome but no candidacy.
Winning a Result begins a term as a Member, whose votes and
bills are a later layer's data, keyed by Bioguide ID where the
money is keyed by FEC candidate ID. Person is not built yet:
nothing joins across roles today, so the name is the bridge.
It gets built when the first cross-role join lands, the
member-to-candidate crosswalk.

The model, drawn. Solid borders are built; dashed borders are
designed above and not yet built; the Congress boxes are later
layers.

![The data model](../assets/data-model.svg)

The diagram is rendered from [assets/data-model.mmd](../assets/data-model.mmd).
When the model changes, update that source and re-render:
`mmdc -i assets/data-model.mmd -o assets/data-model.svg -b white`

## Keys

Every entity has one canonical key. Where a universal external
key exists, the project adopts it; where none exists, the
project mints its own. External IDs are crosswalk data, never
primary keys across sources, and no join depends on a name.

- A Person's key is a PersonId: an opaque number the project
  mints (P000001, P000002, ...), never recycled. It carries no
  meaning, so it can never go stale: names change, districts
  are redrawn, and FEC candidate IDs encode both. All meaning
  lives in the row the ID points to.
- A candidacy's key is its FEC CandidateId, within the
  federal system. A state candidacy's key belongs to its own
  filing system, or it has none; Person is the only join
  across systems. A candidacy links to its Person through the
  crosswalk; one person can hold several candidacies, at once
  and across cycles.
- A committee's key is its FEC CommitteeId, already universal
  across the FEC files.
- A Member is a role a Person plays. The congressional world
  keys members by Bioguide ID, one per person for life, so the
  Bioguide ID lives on the Person's crosswalk entry, and votes
  and bills join through it.
- A race's key is the pair (election, race_id): race_id names
  the seat within its election, built by the project's own
  rule (state, office, district, party), and the election
  supplies the cycle, stage, and jurisdiction that make it
  unique — MI-09 recurs every two years, and in state races
  besides. A publisher's race_id column is a checked
  attribute, not the key.
- A roll call's key, when votes land, is congress, chamber,
  and roll number; a bill's is congress, type, and number.

The crosswalk is a file family like the others: a pinned
source, a reader, and a Person holding the surrogate key and
the external IDs it joins (FEC candidate IDs, Bioguide,
GovTrack, OpenSecrets). The seed source for members is the
@unitedstates congress-legislators dataset, which already maps
Bioguide IDs to FEC candidate IDs. Candidates who never served
gain a Person entry when a join first needs one, added by hand
with its source, the same discipline as the match overrides.
