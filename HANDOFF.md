# Handoff

Where the work stands, for whoever picks it up next (a person, Claude Code or another agent). Read
`AGENTS.md` and `VISION.md` first. This file is rewritten at each stop, not appended to. Every line names a
PR or branch so it can be checked against the repo; where this file and the repo disagree, the repo wins.

Last updated Dec 22, 2026. The status lines were checked against the merged pull requests and master at `0411d40`.

## Priority (Craig)

Implement all of SPEC.md as a stack of small PRs, app-visible work first, and after each PR go straight to the next
until the spec is done; stop only for a blocker (a decision, a credential, a data gap). PRs merge as soon as
they are ready (see Craig's working rules below).

## Working now

- **Votes factor of the verdict** (RRL votes pilot): merged so far are the tier map on the published roll call
  kinds (315), the bill and direction of each procedural vote (319) and the rule for which procedural votes
  count, `scored_procedural_votes` (321). Nothing is published from it and the site does not read it. Next: the
  site's half, which combines the final and procedural lines under the 25% cap, then the verdict screen.
  Craig's Dec 22 calls: a member with only procedural votes on the rated bills is scored on those alone; score
  now without the text-changed gate, and say so wherever the score shows. PR 317 (docs only, open) lists five
  blocking questions that predate these three PRs.
- **Funding factor** (VERDICT.md build step 2): built. `window_totals` (306) feeds `member_funding`, generated from
  `rules/rrl/funding.rrl`, published and in D1 (314). The verdict does not read it yet. Design settled with Craig
  Dec 21, 2026: the denominator covers the same cycles as each mark's window, from the campaigns' own summary
  reports; a member whose only tracked money is UDP spending for them scores 0; a member with nothing tracked and
  nothing countable gets a null score with a reason; `no_money` keeps no funding factor.
- **CES fetch fail-soft** (311, merged): a CES year Dataverse can't serve keeps last night's stored record, marked
  `reused_from` in the manifest; with no stored record, the fetch still fails.
- **Consequence headlines** (304, merged; PLAIN_ENGLISH.md): undo-style resolutions with no short title get a
  `headline`; cards without one use the rewrite in `bill-title.ts`. Snapshot 2026-12-22 has no headlines, amendment
  entries or main pieces yet. PR 318 fixed a publish failure on a bill with both a headline and main pieces.
  Check `explainers.json` after the next nightly.
- **Bill rater redesign** (302, merged): member picked up front, one text layer per card, the answer bar pinned to
  the bottom, and a continuous flow that offers the verdict after five ratings. Not in it, by design: the funding
  factor and the values dials.
- **Upcoming bills** (318, merged): Explore's Upcoming view lists the House's posted schedule from `upcoming.json`,
  which the first nightly after the merge publishes. Still to come: forecasts and the Senate floor log.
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
  PR 285 centralizes durable explainer filenames (S6). Next are the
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
  PLACEHOLDER because the pipeline publishes no committee actions). Find your rep (`-rep`, step 105; reads the real
  ZIP district files since PR 316). Be the Speaker (`-speaker`, steps 11, 12, 15; real step 13 stays PLACEHOLDER: no committee or floor-schedule history published). Whip the votes (`-whip`, steps 16, 19; step 17 now reads the closest published roll call where the parties split and someone crossed, from votes.json, independents left out; step 18 stays PLACEHOLDER). Be the member (`-member`, steps 20, 22; the check now reveals each party's share of yea and nay votes cast with its majority, from votes.json; step 21 stays PLACEHOLDER, no district data). Follow a dollar (`-dollar`, steps 23, 25; step 24 stays PLACEHOLDER: it needs the reader's own rep). Read the floor (`-floor`, steps 161, 162; the transcript stays PLACEHOLDER: the Congressional Record is not fetched). the level 2-7 choices (`-levels`, the 24 choice toys and five checks; each real moment stays PLACEHOLDER, most still to pick). Level 4 motions (`-level4`, steps 1041-1044, 1046; each motion shows the newest published roll call on it from votes.json, fetched once per page). Run for the seat (`-run`, steps 203, 205; step 204 stays PLACEHOLDER, it needs the reader's rep). Follow the money, deeper (`-paths`, steps 303, 305; step 304 stays PLACEHOLDER, it needs the reader's rep). Pass a budget (`-budget`, steps 403, 405; step 404 stays PLACEHOLDER: no shutdown history published). The veto fight (`-veto`, steps 503, 505; step 504 stays PLACEHOLDER: no veto history published). Who handles it? (`-home`, steps 603, 605; step 604 stays PLACEHOLDER, it needs the reader's address). Weigh a reform (`-reform`, steps 703, 705; its case for and against stays PLACEHOLDER, a draft that needs sourcing). Next, in order: nothing; every toy is ported.
- **Verdict result screen**: in are the member picker with ZIP and location search (115, 255, 286), "Matches you: X%"
  with a reason per rated bill (115), the money line and Start over (117), the evidence page (121), swipe cards with
  ink stamps (128), the receipt slip and stamp (135), the share card (137) and the why-the-stamp sentence (201).
  Not yet: voters-vs-funders tally, promises line, anti-democracy box, forecast block, challengers link.
- **Cutover (PR 114), partial and ahead of the gate at Craig's word:** `/` is the app's two doors with a header nav and
  an "Older pages" footer line; the receipt front page moved to `/receipt`; `AppLayout` lost `noindex` and the preview tag
  (every app page is now indexable; story step 7 reads "coming soon"); `/receipts/app` redirects to `/`
  through `site/public/_redirects` (checked live Dec 22, 2026). Not done: moving the other app pages to the
  root, the hidden previews, the prototype, the cleanup in `CUTOVER.md`. Only the incoming Congress gate box is ticked.
- **CI runtime pass** (Dec 15, PRs 224 and 226): each fetch source logs its elapsed time and manifest-file count.
  The older-cycles trigger and cache key stay as they were, because `fec/closed_cycles.py` imports from
  `fec/fetch_raw.py`, which imports most of `fec/`.
- Job logs: `gh api repos/craigSochocki/receipts-v2/actions/jobs/<job id>/logs`. Dry run without a PR:
  `gh api -X POST repos/craigSochocki/receipts-v2/actions/workflows/pipeline-nightly.yml/dispatches -f ref=<branch>
  -f 'inputs[dry_run]=true'` (use `-f`, not `-F`, for a numeric string input like `lda_sample_pages`).
- Repo is not ruff-format clean at baseline: run `ruff check`, not `ruff format`, on existing files.
- Never guess a wording: the sandbox cannot reach clerk.house.gov, senate.gov, lda.gov or govinfo.gov.

## Next, in order

1. The site's half of the votes factor, then the verdict screen with both factors and the values dials (VERDICT.md).
2. Anti-democracy box: needs a published list of roll calls that count as votes against democracy itself. That list is
   Craig's call; bring a proposal, do not invent it (votes Task 8, uses the review queue).
3. Rest of the result screen (tally needs polls and lobbying positions; promises need step 5), challenger comparison.
4. Explore Bills tab: "Who got their way?" needs polls and lobbying positions; Upcoming needs forecasts and the Senate
   floor log.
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
| 4 Bills and amendments | done: 98 (GovInfo BILLSTATUS), 146 (amendments), 147 (bills split), 303 (bill texts). The Congress.gov fetch (93) is built but left out of the nightly (97). 118th Congress bills not added |
| 5 Lobbying (LDA) | done: 105 (fetch), 106 (bills), 107 (funders). Open: the terms need the pull date cited plus a "cannot vouch" line |
| 6 Vote record | done: votes published whole (299) and in D1 (300) |
| 7 Swipe rule | done: 108, refined in 119 |
| 8 Anti-democracy list | not started (uses the review queue) |
| 9 Screen files | done: `verdict.json` (109), member votes (100) |
| 10 Docs | with each task |
| 11 Hourly vote-day run | not started |
| 12 Hidden pages | partial: 68 (`/receipts/votes` lists House and Senate) |
| 13 Member page votes | done: 100 (the app's Votes tab) |

### Live layer (`2026-12-07-live-layer.md`)
Tasks 1, 1a, 2, 3, 4, 5, 6, 8, 9, 10, 11: done (64, 65, 67, 71, 72, 76, 78, 80, 82, 83, 89, 92; explore file 49). Task 13 dropped
(hourly Actions run instead). Task 12 docs: 90 merged; Methodology page section deferred to cutover.
Task 7 (pick the model): eval built (86, 87), not run. The ask box still answers "can't answer" after 95.
Craig's setup: add Workers AI Read and D1 Read to the `CLOUDFLARE_API_TOKEN`; run the "Ask box eval" with 2-3 models
from `site/ask-eval/models.json`; pick the model (one-line change in `site/functions/api/ask.ts`); set AI Gateway
`receipts-ask` limits; R2 lifecycle rule on `receipts-shared` (delete `misses/` after 30 days). Ask box is on hold by Craig's word.

### Polls and funders (`2026-12-07-challengers-and-polls.md`)
Task 1 review queue data and page: done (73, 75); the page now shows one item at a time, saves calls to D1 and
orders by priority (230, 294). Task 2 CES: license check done (81, all years CC0); items seed and subsetting not
started (Dataverse unreachable from the sandbox; work goes through dry runs). Tasks 3-9: not started; 4-8 waited on
votes Tasks 5-6, now done. Tasks 10-13 are folded into the step 5 plan.

### Step 5 (`2026-12-08-step-5-promises-challengers-forecasts.md`)
Plan merged (79). Task 1 done: 85 (House schedule fetch), 88 (starting-point check: start 94.0% vs majority line 71.4%).
Task 2: the Upcoming view reads `upcoming.json`, built from the staged schedule (318). Still open: the published
`floor_schedule` table with each copy's SHA-256 and the `ask_floor_schedule` view, on the unmerged branch
`claude/step5-floor-schedule` @ d42ed00 (redo on master, do not merge). Tasks 3-8 not started. Statement and promise
groundwork is in: campaign sites fetched and read (205-207, 209), bill mentions found (210), and proposals in the
review queue (211, 213, 217, 231, 236). No promise is published yet. The Senate forecast start is Claude's call.

### Done plans
Reshape and pipeline skeleton, screen files and snapshots, Congress turnover (PRs 24-43, 52-62 for the app): done.
Cutover (`CUTOVER.md`, 63): partly flipped (114, see Working now); the rest waits on the gate.

## The app (`site/src/pages/receipts/app*`)
In: story steps 1-6 and 8-10 as labeled, explore (Party, Clean, Dirty, People-funded chips; Members and Donors tabs),
Bills tab (Decided and Upcoming), member page with ledger and Votes tab, member profile, ask box, step 9 and the
verdict through the share card. Not in: story step 7 ("coming soon") and the result screen pieces listed above.
Craig's phone check of the app is still owed.

## Craig's working rules
Small PRs, stacked by base branch (no `gh stack`). Merging (Craig, Dec 22, 2026): "From now on merge all PRs when
they're ready." Where `AGENTS.md` still has a pull request wait for Craig to merge it, this wins. Checks must pass, and a PR
that changes fetching or the pipeline still gets its real-data dry run first. Do not sit watching CI. One workstream
at a time. US spelling. Placeholder data is labeled. Flag anything not asked for. One design question at a time with a
visual. Never tune verdicts toward far-right authoritarian ends.

## Other open items
- Values-weighted verdict (VERDICT.md): design approved by Craig Dec 9, 2026. The verdict blends a
  votes factor (passage, plus procedural under the Learn spec's gates, tiers and caps) with a funding
  factor (share of money raised, from the marks record), weighted by visitor dials; default money
  weight 35%. Whole votes and the funding factor are built; the votes factor is in progress and the verdict
  screen is next (see Working now).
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
  nothing consumes them until the verdict screen. The votes pilot is under way (see Working now), then cutover
  (escape-hatch count is zero; the hand-built stack stays authoritative until then).
- Bills model redesign (BILLS_MODEL.md): approved by Craig Dec 9, 2026. Three steps, each its
  own PR: stage the Senate amendment target field and build amendments; split bills into identity and
  bill_details; publish votes whole and move the swipe filter into the screen models. Steps 1 (amendments)
  and 2 (the bills split, with bills, bill_details and roll_calls loading into D1) are merged (#146, #147).
  Step 3 is merged (#296, #298-#300; Craig's go, Dec 21, 2026): PR 1 adds roll_calls.roll_call_kind, the
  precise kind the verdict's procedural tier table needs (the swipe kind, else a procedural kind, else
  other), beside the unchanged swipe_kind; PR 2 moves the counted-only filter into the screen and profile
  models that lack one; PR 3 publishes votes whole (position nullable, with
  assert_vote_positions_recognized keeping the loud failure on unrecognized wordings); PR 4 enrolls votes
  in D1 (Craig's Dec 21 call, superseding the Dec 9 free-tier call below).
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
- Branches to delete (Craig's yes first). Fully in master: `claude/agents-merge-rules`, `claude/learn-content-template`,
  `claude/learn-jargon-rollout`, `claude/nice-lovelace-7g14uj-bill`, `-budget`, `-dollar`, `-run` and
  `claude/project-thread-cgco5c`. Scratch, holding unmerged commits: `claude/lda-probe`,
  `claude/diagnose-summary-duplicates`, `claude/rerun-duplicate-fix` and `claude/check-earmarks`.
- Small fixes: 22Z refunds with blank OTHER_ID dropped (add a count); `congress.ts` escapes and unknown marks; empty
  congresses bare headings; UDP spending against an opponent never reads `udp`; `donors.ts` local types to generated types.
- Open calls for Craig: filing link format; donor top-500 cutoff; Clean rule needs FEC independent expenditure data
  for outside spending; Jan 3 check that the roster switched to the 120th Congress.
- Local testing: `pip install -e '.[dev,pipeline]'` works in the cloud container and the dbt tests run there, slowly.
  CI runs the full suite in three shards.

## How to hand off
Update this file in the same commit as the work, push, then stop. Unpushed work is lost when the container ends.
