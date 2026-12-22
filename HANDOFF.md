# Handoff

Where the work stands, for whoever picks it up next (a person, Claude Code or another agent). Read
`AGENTS.md` and `VISION.md` first. This file is rewritten at each stop, not appended to. Every line names a
PR or branch so it can be checked against the repo; where this file and the repo disagree, the repo wins.

Last updated on `claude/ces-fail-soft`, the CES fetch fail-soft after the Dec 22, 2026 nightly failure. Older workstreams still
carry the Dec 15 stop-state where they have not been updated since.

## Priority (Craig)

Implement all of SPEC.md as a stack of small PRs, app-visible work first, and after each PR go straight to the next
until the spec is done; stop only for a blocker (a decision, a credential, a merge, a data gap). PRs merge under
the rules in `AGENTS.md`.

## Working now

- **CES fetch fail-soft** (branch `claude/ces-fail-soft`, PR pending Craig's merge): the Dec 22, 2026
  nightly failed at Fetch when Harvard Dataverse returned a sustained 504 for the CES dataset records
  and the fetch had no fallback, so no Dec 22 snapshot published. A CES year Dataverse can't serve now
  keeps last night's stored record, marked `reused_from` in the manifest; with no stored record to stand
  in, the fetch fails as before. Other sources are unchanged.

- **Funding factor (VERDICT.md build step 2)**: design settled with Craig Dec 21, 2026 — the score's denominator
  covers the same cycles as each mark's window ("match the window"), summed from the campaigns' own summary
  reports (weball/webl, the career_money definition; individual money combined, no itemized split); a member
  whose only tracked money is UDP spending for them scores 0 (dirty share maxes at 100%, and the cap applies
  generally since UDP never sits in the denominator); a member who kept nothing tracked and raised nothing
  countable gets a published row with a null score and a stated reason; `no_money` keeps no funding factor.
  PR 1 (branch `claude/funding-term-totals`) adds `window_totals` in the rules layer: per congress, candidate
  and mark_kind, the window's individual, committee and party cents and their total, zeros when no summary
  reports any. Next: PR 2 publishes the funding scores from the marks and these totals (kept out of D1),
  PR 3 enrolls them in D1. The RRL funding pilot (below) now publishes the same scores as `member_funding`,
  generated from `rules/rrl/funding.rrl` and enrolled in D1, additively; the hand-built stack stays
  authoritative until the RRL cutover, and the golden diff between the two runs in the test suite.
- **Consequence headlines** (branch `claude/consequence-headlines`, PR pending Craig's merge): Craig's
  Dec 21, 2026 design (PLAIN_ENGLISH.md, "Consequence headlines"). A published rendering for an
  undo-style resolution with no short title — a CRA disapproval in any form, a D.C. Council
  disapproval, or an emergency termination; 30 of the 39 no-short-title cards in snapshot
  2026-12-21 — now carries a `headline`: the bill's direct consequence for regular people,
  generated in the same call (a prompt suffix; the bake-off template is untouched), gated with
  the rendering (a failing headline holds the whole rendering), and carried through the screen
  as a HeadlineExplainer entry and through the review queue like main_pieces. Cards with a
  headline wear it as the title, with the mechanism in the kick line and the full official title
  in the full-record fold; held or absent renderings get no headline, and those cards fall back
  to the deterministic rewrite in bill-title.ts, which now catches every CRA variant (including
  "Providing congressional disapproval" with no "for" — H.J.Res. 89, 87, 88) and cuts the rule
  name at the first ";". Not yet run live: the first nightly after merge regenerates the 30
  eligible bills once (29 published, 1 absent) so their headlines can join their entries.

- **Bill rater redesign** (branch `claude/bill-rater-redesign`, PR pending Craig's merge): Craig called the
  Door 2 rater "very clunky" Dec 21, 2026 and approved the mockup (Space `bill-rater-redesign-mockup`) the
  same day. The verdict page now: the member is picked up front (name search or ZIP, with "Skip for now";
  a stored member skips the step and the result opens straight to the score), each card carries one text
  layer (the published plain-English rendering, or the CRS sentence — with the held note in front of it
  when a rendering was held) over one compact metadata line, the CRS sentence for published cards plus the
  funders paragraph and Congress.gov link sit in a "The full record" fold, the Support/Oppose/Skip bar is
  pinned to the bottom of the screen, and the flow is continuous — no rounds and no "Keep swiping"; five
  ratings (FIRST_ROUND, now the unlock threshold) put a "Your verdict is ready" button in the progress
  strip, and the ratings list shows only at the end of the list, with a folded "Your ratings so far" under
  the strip meanwhile. Ratings still persist under `receipts.ratings.v1`; the result screen's inputs and
  scoring are unchanged. Not built, by design: the funding factor and the values dials (their own thread).

- **Plain-English bills, Cycle 1** (spec `PLAIN_ENGLISH.md`, design PR 260): shipped Dec 19–20, 2026.
  PRs 261 (generation module), 262 (nightly wiring and producer), 263 (callthemap manifest fix),
  264 (explainers.json publish slice), 265 (cost-estimator fix), 266 (site rendering, live) and 267
  (five explainer-lifecycle defects found by the Dec 20 launch review: repeat settlement, pending-batch
  overwrite, fail-open state restore, wrong-source hash, paid submission reachable from dry runs).
  The nightly runs live (`EXPLAINERS_SUBMIT=true`): first production collect published 213 of 214
  normal-treatment cards; H.R. 7744 is held (its short line fails the one-sentence gate) and retries
  nightly. The review queue's correction loop shipped Dec 21, 2026 (PRs 287–292): D1 queue
  tables and the Access-gated decision API (287), the visitor flag endpoint and card button
  behind Turnstile (288; Turnstile configured Dec 21, 2026 and active), the review page's
  merged waiting list (289), `generate.py` queue awareness — a queued bill freezes instead of
  retrying and a rejection reason guides the regeneration (290), the nightly absorb, which
  applies decisions and files held rows and flags (291), and the queue record exporter to
  `rules/queue/record.csv` (292). Still to verify: the loop end to end on a real nightly —
  H.R. 7744's held row should file as a queue item Craig can decide on. The massive treatment
  shipped Dec 21, 2026 (this branch): generation and its gates, the MassiveExplainer screen
  entry (an ordinary entry's shape is unchanged), the card's pieces list, and the queue's
  rendering paths carrying the pieces. The amendment treatment shipped Dec 21, 2026
  (this branch): the amendments table carries each amendment's GovInfo Bill Status item
  (description, billstatus_purpose, billstatus_number) joined through the recorded vote
  the item claims — never through amendment numbers, which are two different numberings
  in the House — and amendment cards render "what it changes" from that text under its
  label, through the same gates, cache and cap; held amendments freeze in held.json but
  are not filed into the bill-keyed review queue. On snapshot 2026-12-21 all 28
  amendment cards match exactly one item and every item carries text. Still to build:
  the statements section, which has no source pipeline —
  PLAIN_ENGLISH.md names the voices, sources and selection rule, but no fetcher or dataset
  for statements about a specific bill exists, and none was invented. The fallback
  generation is built (Dec 21, 2026): a no-summary bill renders from the bill's own text,
  or the document it acts on, labeled as such, through the same gates, cache and review
  queue. The bill texts joined the fetch Dec 21, 2026 (GovInfo's BILLS bulk files, staged
  as stg_govinfo__bill_texts and joined into the producer), so the 4 fallback cards render
  from their own words; acted-on documents are still not fetched — no bulk source carries
  them — so that half of the fallback still waits.
- **Repo hygiene** (28 findings across all phases). PRs 268–271 updated status,
  pinned PyYAML and added `CHANGE_MAP.md`. PR 272 added shared shard examples (S1/T2),
  273 tested CI path selection, 274 shortened the README and 275–279 split the profile renderer.
  PR 280 closed Phase A with shared profile helpers, both CI
  gates for the shard fixture, repaired diagram links and the validation fingerprint warning.
  Phase B starts with S4. PR 281 discovers the pipeline packages and checks installed
  metadata. PR 282 expands mypy to all 14 packages. PR 283 checks fetch ownership
  (S3) and PR 284 shares an example decision across the API, exporter and dbt (S5/T2).
  `codex/s6-explainer-state` centralizes durable explainer filenames (S6). Next are the
  exporter recipes (C1). Protect the checker fingerprint before splitting screen models
  (S2) and verify external callers before deleting any reader wrappers (B1).
- **Member profile, slice 1** (spec `docs/superpowers/specs/2026-12-15-member-profile-design.md`, plan
  `docs/superpowers/plans/2026-12-15-member-profile-slice-1.md`): PR 237 (`claude/member-profile-slice1-3tidzq`,
  `profiles/<id>.json`), PR 238 (`-page`, `/receipts/app/profile`, merge `68928dc`) and PR 239 (`-links`,
  names link to the profile, merge `a1e3413`) are all merged. Follow-on polish merged as PRs 257–259.
  Not in slice 1: the "voted their way"
  tally (no source for funders' sides), promises in funder rows (none publish), portrait (slice 2), badges (slice 3).
- **Learn at /learn** (docs/decisions.md, Dec 14): the prototype ported as a stack of PRs, stacked by base
  branch. PR 1 (`claude/nice-lovelace-7g14uj`) is the shell: steps, pinned picture, scroll, jump links, saved
  progress, every toy a PLACEHOLDER stub. Then one toy per PR, each on `claude/nice-lovelace-7g14uj-<toy>`
  based on the one before. A toy PR adds its island in `site/src/components/learn/`, its pictures and its
  gates in `site/src/lib/learn-course/toys.ts`. Ported: Push a bill (`claude/nice-lovelace-7g14uj-bill`, steps 1, 3, 4, 9; its real-world step 7 stays
  PLACEHOLDER because the pipeline publishes no committee actions). Find your rep (`-rep`, step 105; the zip lookup is PLACEHOLDER,
  no zip-to-district data). Be the Speaker (`-speaker`, steps 11, 12, 15; real step 13 stays PLACEHOLDER: no committee or floor-schedule history published). Whip the votes (`-whip`, steps 16, 19; step 17 now reads the closest published roll call where the parties split and someone crossed, from votes.json, independents left out; step 18 stays PLACEHOLDER). Be the member (`-member`, steps 20, 22; the check now reveals each party's share of yea and nay votes cast with its majority, from votes.json; step 21 stays PLACEHOLDER, no district data). Follow a dollar (`-dollar`, steps 23, 25; step 24 stays PLACEHOLDER: it needs the reader's own rep). Read the floor (`-floor`, steps 161, 162; the transcript stays PLACEHOLDER: the Congressional Record is not fetched). the level 2-7 choices (`-levels`, the 24 choice toys and five checks; each real moment stays PLACEHOLDER, most still to pick). Level 4 motions (`-level4`, steps 1041-1044, 1046; each motion shows the newest published roll call on it from votes.json, fetched once per page). Run for the seat (`-run`, steps 203, 205; step 204 stays PLACEHOLDER, it needs the reader's rep). Follow the money, deeper (`-paths`, steps 303, 305; step 304 stays PLACEHOLDER, it needs the reader's rep). Pass a budget (`-budget`, steps 403, 405; step 404 stays PLACEHOLDER: no shutdown history published). The veto fight (`-veto`, steps 503, 505; step 504 stays PLACEHOLDER: no veto history published). Who handles it? (`-home`, steps 603, 605; step 604 stays PLACEHOLDER, it needs the reader's address). Weigh a reform (`-reform`, steps 703, 705; its case for and against stays PLACEHOLDER, a draft that needs sourcing). Next, in order: nothing; every toy is ported.
- **Site builds failing on master** (run 48228472940): `tests/app-member.spec.ts` still asserted `noindex`, which the
  cutover (PR 114) removed from `AppLayout`. Fix is on `claude/fix-member-spec-noindex` (one line, no PR opened yet):
  open it and ask Craig to merge. PR 115's branch (`claude/verdict-result`) has the same failure until it merges master.
- **PR 115** (`claude/verdict-result`): after the ratings, a member name picker and "Matches you: X%" with one reason per
  rated bill (`site/src/lib/app-verdict.ts`, `verdict.astro`). Not yet: zip lookup (no zip-to-district data), voters-vs-
  funders tally, promises line, money ladder line, anti-democracy box, forecast block, challengers link, evidence screens,
  "Start over". CI was not green when I stopped; check it.
- **Lobbying sample run** 48227872648 (master, `lda_sample_pages=40`, real R2 publish) was still fetching. An earlier
  4-page sample published snapshot 2026-12-09.2 with `verdict.json` holding zero cards (about 100 filings a quarter of
  about 27,000). Check `https://receipts-v2.pages.dev/data/latest/verdict.json` for cards. The 07:00 UTC nightly does the
  first full load: a sample quarter carries a `sample.json` mark (PR 113), so the nightly refetches it whole.
- Merged this session: 105-109 (lobbying fetch, staging, mentions, funders, `bill_lobbying`, swipe rule, `verdict.json`),
  110 (swipe page), 111 (money-group counts on cards: `int_member_groups`), 112 (story step 9 stepper), 113 (hand-run
  sample input), 114 (cutover of the landing page). Step 9 is a Back/Next stepper over `verdict.json`, not a gesture.
- **Cutover (PR 114), partial and ahead of the gate at Craig's word:** `/` is the app's two doors with a header nav and
  an "Older pages" footer line; the receipt front page moved to `/receipt`; `AppLayout` lost `noindex` and the preview tag
  (every app page is now indexable; story step 7 still reads "placeholder" publicly); `/receipts/app` redirects to `/`
  through `site/public/_redirects` (the redirect has not been seen running). Not done: moving the other app pages to the
  root, the hidden previews, the prototype, the cleanup in `CUTOVER.md`. No gate box is ticked.
- **Skip-fetch branch** `claude/skip-fetch-on-pr` (be17a11): pushed, dry run green, never opened as a PR; the merged
  `reuse_night` input and PR file-path rule may already cover it. Verify before doing anything.
- **CI runtime pass** (Dec 15, PRs 224 and 226): each fetch source logs its elapsed time and manifest-file count.
  The older-cycles trigger and cache key stay as they were, because `fec/closed_cycles.py` imports from
  `fec/fetch_raw.py`, which imports most of `fec/`.
- Remote branch `claude/lda-probe` is left over; Craig deletes it on GitHub (delete was refused here).
- Job logs: `gh api repos/craigSochocki/receipts-v2/actions/jobs/<job id>/logs`. Dry run without a PR:
  `gh api -X POST repos/craigSochocki/receipts-v2/actions/workflows/pipeline-nightly.yml/dispatches -f ref=<branch>
  -f 'inputs[dry_run]=true'` (use `-f`, not `-F`, for a numeric string input like `lda_sample_pages`).
- Repo is not ruff-format clean at baseline: run `ruff check`, not `ruff format`, on existing files.
- Never guess a wording: the sandbox cannot reach clerk.house.gov, senate.gov, lda.gov, govinfo.gov or the site.

## Next, in order

1. Open the fix PR for the failing site build; merge master into 115.
2. Anti-democracy box: needs a published list of roll calls that count as votes against democracy itself. That list is
   Craig's call; bring a proposal, do not invent it (votes Task 8, uses the review queue).
3. Rest of the result screen (tally needs polls and lobbying positions; promises need step 5), then evidence screens,
   challenger comparison, gesture swiping with ink stamps.
4. Explore Bills tab (Decided view needs polls and lobbying positions; Upcoming needs `claude/step5-floor-schedule`).
5. Named blocs (crypto, defense, pharma), step 7 clusters, member page promises list, Playwright spec for the Votes tab,
   "What's in it" line and its review queue, overrides for `bill_mentions`, the narrower funder test, stage the Senate
   `amendment_to_document_number` (amendment cards with no bill key are excluded until then), backfill lobbying before 2025
   through the monthly workflow.

Flags Craig has seen or should: registrations (RR, RA) are dropped and the amendment rule is my reading; the funder test
counts any contribution or independent expenditure; reasons say "voted", not "passed"; a member not on a seat is not
counted in bloc splits and one who did not run reads as group `none`; the `other` bloc count is untested.

## Plans and where each stands

Plan files carry no ticked boxes. This table is the progress record. PR numbers are merged unless noted.

### Votes (`docs/plans/2026-12-07-votes.md`)
| Task | State |
| --- | --- |
| 1 House roll calls | done: 77 (sitting Congress), 84 (115th-118th, closed store) |
| 2 Senate roll calls | done: 66, 77, 84 |
| 3 Member IDs on the crosswalk | done: 69 (plus `members_never_sworn.csv` seed, Claude's invention, flagged) |
| 4 Bills and amendments | bills done via GovInfo BILLSTATUS: 93 (Congress.gov, nightly skips it, 97), 98 (GovInfo). Amendments not done: branch `claude/votes-amendments`, old base, Congress.gov calls; redo against BILLSTATUS amendments. 118th Congress zips not added |
| 5 Lobbying (LDA) | not started. Ask Craig: terms need pull date cited plus "cannot vouch" line; `LDA_API_KEY` unverified |
| 6 Vote record | next (see Working now) |
| 7 Swipe rule | not started |
| 8 Anti-democracy list | not started (uses the review queue) |
| 9 Screen files | not started |
| 10 Docs | with each task |
| 11 Hourly vote-day run | not started |
| 12 Hidden pages | partial: 68 (`/receipts/votes` lists House and Senate) |
| 13 Member page votes | not started (this is the app Votes tab, priority 1) |

### Live layer (`2026-12-07-live-layer.md`)
Tasks 1, 1a, 2, 3, 4, 5, 6, 8, 9, 10, 11: done (64, 65, 67, 71, 72, 76, 78, 80, 82, 83, 89, 92; explore file 49). Task 13 dropped
(hourly Actions run instead). Task 12 docs: 90 merged; Methodology page section deferred to cutover.
Task 7 (pick the model): eval built (86, 87), not run. The ask box still answers "can't answer" after 95.
Craig's setup: add Workers AI Read and D1 Read to the `CLOUDFLARE_API_TOKEN`; run the "Ask box eval" with 2-3 models
from `site/ask-eval/models.json`; pick the model (one-line change in `site/functions/api/ask.ts`); set AI Gateway
`receipts-ask` limits; R2 lifecycle rule on `receipts-shared` (delete `misses/` after 30 days). Ask box is on hold by Craig's word.

### Polls and funders (`2026-12-07-challengers-and-polls.md`)
Task 1 review queue data and page: done (73, 75). Redesign to swipe cards is decided but unbuilt; open question: how a
reviewer gives the reason (reason chips was the pick). Task 2 CES: license check done (81, all years CC0); items seed
and subsetting not started (Dataverse unreachable from the sandbox; work goes through dry runs). Tasks 3-9: not started;
4-8 wait on votes Tasks 5-6. Tasks 10-13 are folded into the step 5 plan.

### Step 5 (`2026-12-08-step-5-promises-challengers-forecasts.md`)
Plan merged (79). Task 1 done: 85 (House schedule fetch), 88 (starting-point check: start 94.0% vs majority line 71.4%).
Task 2 in progress: branch `claude/step5-floor-schedule` @ d42ed00, no PR, full tests not run; adds the
`ask_floor_schedule` view. Tasks 3-18 not started. Open: Q5 forecast starting party line is decided in the plan; the
Senate start is Claude's call.

### Done plans
Reshape and pipeline skeleton, screen files and snapshots, Congress turnover (PRs 24-43, 52-62 for the app): done.
Cutover (`CUTOVER.md`, 63): checklist waiting on the gate, nothing run.

## The app (`site/src/pages/receipts/app*`)
In: story steps 1-6 and 8-10 as labeled, explore (Party, Clean, Dirty, People-funded chips; Members and Donors tabs),
member page and ledger, ask box. Votes tab on the member page is in, and step 9 and the verdict (cards, picker, match score) are in. Not in: Bills tab, story step 7 (placeholder), the rest of the result screen.
Craig's phone check of the app is still owed.

## Craig's working rules
Small PRs, stacked by base branch (no `gh stack`). Site-only PRs run site checks only. Real-data dry run only for PRs that
change fetching or the pipeline; Craig merges those once green. Other PRs merge under the rules in `AGENTS.md`
(site-only and small visual fixes on green; new screens and toys after a preview and Craig's OK). Do not sit watching CI. One workstream
at a time. US spelling. Placeholder data is labeled. Flag anything not asked for. One design question at a time with a
visual. Never tune verdicts toward far-right authoritarian ends.

## Other open items
- Values-weighted verdict (VERDICT.md): design approved by Craig Dec 9, 2026. The verdict blends a
  votes factor (passage, plus procedural under the Learn spec's gates, tiers and caps) with a funding
  factor (share of money raised, from the marks record), weighted by visitor dials; default money
  weight 35%. Not built. Build order: bills step 3 (whole votes) first, then the funding factor, then
  the verdict screen. Step 3 is merged; the funding factor is in build (see Working now).
- RRL (RRL.md): a rules language for the verdict — design decided by Craig Dec 21, 2026. The verdict's
  factors and blend would be written once as `.rrl` files (one per factor, plus verdict.rrl) and compiled
  into the dbt models, their tests, the publish registration, the D1 schema, the API views, the ask
  samples, the site's verdict spec, and the method-page text. Strictly typed (cents/share/score/count/
  weight), three-state results (value, null-with-reason, absent), versioned frozen by Congress, and not
  Turing complete by design. Build order in RRL.md: this spec, then parser + validator, then
  generators, then the funding pilot (golden diff against the hand-built stack), then the votes pilot,
  then cutover. Spec, parser + validator and both generator steps are built and merged (#307–#310,
  readability amendment #312). The funding pilot is merged (#314): the production ruleset lives in
  `rules/rrl/`, the funding model is generated into the rules layer, `member_funding` is published
  and enrolled in D1 additively (the site and verdict do not read it yet), and the golden diff
  against the hand-built stack runs in `pipeline/tests/test_rrl_pilot.py` — empty on both test
  worlds. The compiler also emits the verdict spec and method text for the production ruleset;
  nothing consumes them until the verdict screen. The votes pilot was attempted Dec 22, 2026 and
  stopped where the locked docs stop: the tier map and caps in `rules/rrl/votes.rrl` are all the
  docs fully define, and the publish block waits on five decisions for Craig recorded in RRL.md
  ("Votes pilot: what is settled, what is blocked") — direction for procedural votes, the
  component math under the 25% cap, the published shape, the terminal gate's precise test, and
  data for the text-changed gate. Nothing for votes is generated or published, and no fixtures
  were written, since every expected fixture score needs the first two decisions. Remaining:
  Craig's five calls, then the votes pilot, then cutover
  (escape-hatch count is zero; the hand-built stack stays authoritative until then).
- Bills model redesign (BILLS_MODEL.md): approved by Craig Dec 9, 2026. Three steps, each its
  own PR: stage the Senate amendment target field and build amendments; split bills into identity and
  bill_details; publish votes whole and move the swipe filter into the screen models. Steps 1 (amendments)
  and 2 (the bills split, with bills, bill_details and roll_calls loading into D1) are merged (#146, #147).
  Step 3 built Dec 21, 2026 as a stack (Craig's go, Dec 21, 2026): PR 1 adds roll_calls.roll_call_kind, the
  precise kind the verdict's procedural tier table needs (the swipe kind, else a procedural kind, else
  other), beside the unchanged swipe_kind; PR 2 moves the counted-only filter into the screen and profile
  models that lack one; PR 3 publishes votes whole (position nullable, with
  assert_vote_positions_recognized keeping the loud failure on unrecognized wordings); PR 4 enrolls votes
  in D1 (Craig's Dec 21 call, superseding the Dec 9 free-tier call below). Next in VERDICT.md's build
  order: the funding factor, then the verdict screen.
  Related call, also
  Dec 9: bills and roll_calls load into D1 for the ask box; votes stayed out under the free tier. Superseded
  Dec 21, 2026: Craig's "votes can go to D1" call enrolls votes as PR 4 of the step 3 stack (Workers Paid,
  PR #150, gives 2,000,000 written rows a day; the roughly three-million-row first load spans about two
  nights and resumes by design). Per Craig's sequencing call the bills/roll_calls loader change (D1 table
  entries, regenerated schema and views, ask views) was folded into the remodel: it landed with step 2,
  against the split bills shape, not as a standalone build against today's tables.
- Fetch step: since PRs 220 and 222 (Dec 15) a PR dry run fetches only what it changes (about 4 min) and the
  campaign-site crawls run on their own at 06:00 UTC (`pipeline-crawls.yml`). dbt reuses master's build for
  unchanged models (PR 218). Per-source fetch times are in the fetch logs.
- Scratch branches to delete (Craig's yes first): `claude/diagnose-summary-duplicates`, `claude/rerun-duplicate-fix`;
  `claude/check-earmarks` too per CUTOVER.md.
- Small fixes: 22Z refunds with blank OTHER_ID dropped (add a count); `congress.ts` escapes and unknown marks; empty
  congresses bare headings; UDP spending against an opponent never reads `udp`; `donors.ts` local types to generated types.
- Open calls for Craig: filing link format; donor top-500 cutoff; Clean rule needs FEC independent expenditure data
  for outside spending; Jan 3 check that the roster switched to the 120th Congress.
- Local testing: no duckdb or boto3 installed. Pure-Python tests run with stub modules on PYTHONPATH (empty
  `duckdb.py`, `boto3.py`, `botocore/`). dbt tests run in CI only.

## How to hand off
Update this file in the same commit as the work, push, then stop. Unpushed work is lost when the container ends.
