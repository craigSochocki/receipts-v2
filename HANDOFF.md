# Handoff

Where the work stands, for whoever picks it up next (a person, Claude Code or another agent). Read
`AGENTS.md` and `VISION.md` first. This file is rewritten at each stop, not appended to. Every line names a
PR or branch so it can be checked against the repo; where this file and the repo disagree, the repo wins.

Last updated: Dec 9, 2026 (night), on branch `claude/handoff-dec9-ui`.

## Priority (Craig)

Implement all of SPEC.md as a stack of small PRs, app-visible work first, and after each PR go straight to the next
until the spec is done; stop only for a blocker (a decision, a credential, a merge, a data gap). Craig merges
everything (on Dec 9 he asked me to merge PR 132 once; that was that one PR, not a standing rule).

## Working now

No PR is open. This file's branch (`claude/handoff-dec9-ui`) is the only unmerged work.

- **Full lobbying refresh** (workflow run 48232659256, `workflow_dispatch` on master, real R2 publish) was still
  `in_progress` at last look. Its result is unverified. When it finishes, the log has an `INFO snapshot 2026-12-09.N`
  line; Craig opens `https://receipts-v2.pages.dev/data/<snapshot>/verdict.json` (the sandbox cannot reach pages.dev;
  `/data/latest` is only a pointer, files live under the snapshot) and checks three things: H.R. 8800 is titled as the
  NDAA, H.R. 1 as "One Big Beautiful Bill Act" (the short-title fix, PR 120), and each bill has at most one amendment
  card (PR 119). The 07:00 UTC nightly is the backstop.
- Merged this stretch (116-136, except 118, a closed probe): 116 (spec asserts no noindex), 117 (result header, money
  line, Start over), 119 (one amendment card per bill), 120 (skip "for portions of this bill" titles), 121 (evidence
  page behind each reason), 122 (Bills tab), 123 (top ten givers in `member.json`), 124 (party dots), 125 (AIPAC and
  corporate PAC rows always shown, Donors link), 126 (`top_donors` in the test fixture), 127 (bottom sheet and
  tap-a-term glossary), 128 (swipe gesture with ink stamps), 129 (bloc sheets on Explore), 130 (member page tolerates a
  snapshot without `top_donors`), 131-132 (evidence by giver, then by gift, loaded six filings at a time), 133 (home:
  total raised, badge, trust strip, returning-visitor Door 2), 134 (theme switch), 135 (result as a receipt slip with
  verdict stamps), 136 (long donor rows: amount keeps its width, rank column, logo tap target).
- Verdict stamp cut-offs are Craig's (Dec 9): over 85% EARNED IT, under 50% NOT FOR YOU, 50 to 85 ON NOTICE
  (`site/src/lib/verdict-stamp.ts`). The prototype's 70/40 is gone.
- **Cutover (PR 114), partial and ahead of the gate at Craig's word:** `/` is the app's two doors; the receipt front page
  is `/receipt`; every app page is indexable (story step 7 still reads "placeholder" publicly); `/receipts/app` redirects
  to `/` through `site/public/_redirects`. Not done: moving other app pages to the root, hidden previews, the prototype,
  the `CUTOVER.md` cleanup. No gate box is ticked.
- **Checks I could not run here:** Playwright, the Astro build and vitest are CI-only. Local checking is a scratchpad copy
  of `site/src/lib` with `.ts` suffixes on imports and a vitest shim; the shim lacks `toBeLessThan`, `toBeNull`,
  `toHaveLength`, `toBeCloseTo`, so failures from those are shim gaps. Most Dec 9 UI PRs shipped with CI as the first
  real check; Craig's phone is the visual check.
- Remote branches left over, Craig deletes on GitHub: `claude/lda-probe`, `claude/titles-probe`. `claude/skip-fetch-on-pr`
  is gone from the remote. `claude/step5-floor-schedule` @ d42ed00 is unfinished with no PR.
- Job logs: `gh api repos/craigSochocki/receipts-v2/actions/jobs/<job id>/logs`. Dispatch: `gh api -X POST
  repos/craigSochocki/receipts-v2/actions/workflows/pipeline-nightly.yml/dispatches -f ref=<branch>
  -f 'inputs[dry_run]=false'` (use `-f`, not `-F`, for string inputs like `lda_sample_pages`). A non-dry
  `workflow_dispatch` publishes to R2.
- Repo is not ruff-format clean at baseline: run `ruff check`, not `ruff format`, on existing files.
- Never guess a wording: the sandbox cannot reach clerk.house.gov, senate.gov, lda.gov, govinfo.gov or the site. Real data
  reaches me only through CI logs, probe PRs (a workflow on `pull_request` that prints stored downloads), or what Craig pastes.

## Next, in order

1. Share card for the verdict (the last piece of the UI stack Craig approved; thresholds are settled).
2. Bloc sheets in the story (Explore has them, PR 129), and the sheet on member bloc rows (the prototype opens a bloc's
   donors from a bloc row; Total and Corporate PAC rows have no source link because `filingLink()` returns null for
   summary rows).
3. Anti-democracy box: needs Craig's list. My proposal: election-result votes such as the Jan 6, 2021 objections, with roll
   numbers found in our data and confirmed by him; the spec default is that the box does not change the match percent.
4. Money ladder tiers (spec open question 8, Craig's call); zip-to-district (suggest the Census zip-to-district file, via a
   CI probe); the tally "Who got their way?" and the home receipt carousel both need polls and funder positions.
5. Named blocs (crypto, defense, pharma), step 7 clusters, member page promises, Bills Upcoming (needs
   `claude/step5-floor-schedule`), challengers, "What's in it" line and its review queue, overrides for `bill_mentions`,
   the narrower funder test, stage the Senate `amendment_to_document_number`, lobbying backfill before 2025.
6. If the by-giver evidence is slow on members with many filings (a senator had 61), add a per-member givers file from dbt
   (top givers instantly, no filing fetch). That is a pipeline PR and needs a real-data dry run.

Flags Craig has seen or should: person donors group by name and city, so two people of one name in one city merge, and I
asked whether the top-givers list should show individuals or committees only (unanswered); the amendment cap of one per bill
is my reading of choice 3; registrations (RR, RA) are dropped; the funder test counts any contribution or independent
expenditure; reasons say "voted", not "passed"; the home total's wording ("raised by the people in Congress's seats") is mine;
the by-giver grouping runs in the browser from the filing pages and duplicates the SQL's grouping key, so change both together.

## Plans and where each stands

Plan files carry no ticked boxes. This table is the progress record. PR numbers are merged unless noted.

### Votes (`docs/plans/2026-12-07-votes.md`)
| Task | State |
| --- | --- |
| 1 House roll calls | done: 77 (sitting Congress), 84 (115th-118th, closed store) |
| 2 Senate roll calls | done: 66, 77, 84 |
| 3 Member IDs on the crosswalk | done: 69 (plus `members_never_sworn.csv` seed, Claude's invention, flagged) |
| 4 Bills and amendments | bills done via GovInfo BILLSTATUS: 93, 98. Amendments: branch `claude/votes-amendments` is stale; redo against BILLSTATUS amendments. 118th Congress zips not added |
| 5 Lobbying (LDA) | done: 105-109, 113 (sample input), full load in progress (see Working now) |
| 6 Vote record | done: `verdict.json`, `member-votes`, `roll-calls.json` |
| 7 Swipe rule | done: 107 plus 119 (one amendment card per bill) |
| 8 Anti-democracy list | not started (Craig's list; uses the review queue) |
| 9 Screen files | done for verdict, member votes, roll calls |
| 10 Docs | with each task |
| 11 Hourly vote-day run | not started |
| 12 Hidden pages | partial: 68 (`/receipts/votes`) |
| 13 Member page votes | done: Votes tab on the member page |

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
4-8 wait on lobbying positions. Tasks 10-13 are folded into the step 5 plan.

### Step 5 (`2026-12-08-step-5-promises-challengers-forecasts.md`)
Plan merged (79). Task 1 done: 85 (House schedule fetch), 88 (starting-point check: start 94.0% vs majority line 71.4%).
Task 2 in progress: branch `claude/step5-floor-schedule` @ d42ed00, no PR, full tests not run; adds the
`ask_floor_schedule` view. Tasks 3-18 not started. Open: Q5 forecast starting party line is decided in the plan; the
Senate start is Claude's call.

### Done plans
Reshape and pipeline skeleton, screen files and snapshots, Congress turnover (PRs 24-43, 52-62 for the app): done.
Cutover (`CUTOVER.md`, 63, 114): partial (see Working now).

## The app (`site/src/pages/receipts/app*`, home `site/src/pages/index.astro`)
In: home (total raised, trust strip, two doors, returning-visitor text), story steps 1-6 and 8-10 as labeled (step 9 a
stepper over `verdict.json`, PR 112; captions link tap-a-term definitions), Door 2 (`verdict.astro`: swipe cards with ink stamps,
member picker, receipt slip with verdict stamp, reasons linking `evidence.astro`), explore (chips; Members, Donors and
Bills tabs; bloc sheets for AIPAC and Corporate PACs), member page (Money: top ten givers, bloc rows, evidence by giver
then gift, Votes tab; party dots), a Theme switch in every app footer. Shared pieces: `sheet.ts` (`openSheet`),
`glossary.ts`, `party-dot.ts`, `swipe-gesture.ts`, `theme.ts`, `givers.ts`, `bloc-sheet.ts`.
Not in: the share card, Promises tab, challengers, zip lookup, voters-vs-funders tally, forecasts, home receipt
carousel, step 7 (placeholder), Bills Upcoming, money ladder, anti-democracy box.
Craig's phone check is the visual check; he has reviewed donors, member money, giver rows and the logo on his phone.

## Craig's working rules
Small PRs, stacked by base branch (no `gh stack`). Site-only PRs run site checks only. Real-data dry run only for PRs that
change fetching or the pipeline; ask Craig to merge only when green. Craig merges. Do not sit watching CI. One workstream
at a time. US spelling. Placeholder data is labeled. Flag anything not asked for. One design question at a time with a
visual. Short responses. Never tune verdicts toward far-right authoritarian ends.

## Other open items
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
