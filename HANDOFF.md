# Handoff

Where the work stands, for whoever picks it up next (a person, Claude Code or another agent). Read
`AGENTS.md` and `VISION.md` first. This file is rewritten at each stop, not appended to. Every line names a
PR or branch so it can be checked against the repo; where this file and the repo disagree, the repo wins.

Last updated: Dec 8, 2026 (late), on branch `claude/receipts-handoff-ddedzi`.

## Priority (Craig, Dec 8)

Get `/receipts/app` updated with all the data we have, per SPEC.md. Order he picked for votes in the app:
1. Member page Votes tab. 2. Explore, Bills tab (Decided view). 3. Story step 9 (needs the swipe rule, votes Task 7).

All three need the votes plan's Task 6 (published `roll_calls`, `votes`, `bills`) first.

## Working now

- PR 99 merged (b7ccdff, Dec 9): `roll_call_kinds` rule (votes Task 6, PR 1). The branch `claude/receipts-handoff-ddedzi`
  was restarted from master for PR 2.
- PR 2 (branch above, no PR opened yet; Craig opens it): published `roll_calls` and `votes` (`published/roll_calls.sql`,
  `votes.sql`, dataclasses in `model/published.py`, generated `_contracts.yml`, `test_dbt_roll_calls.py`). Deviations from
  plan Task 6, flagged: `votes` holds counted roll calls only (a Speaker election prints names as positions), and has no
  `candidate_ids` (join through the roster); `roll_calls` has no `swipe_kind` filter. Both are kept OUT of D1
  (`NOT_IN_D1` in `model/d1.py`; votes is too many rows, roll_calls waits for the ask box). Not run locally; a dry run
  is dispatched on the branch.
- On the branch after PR 2 (commit "Publish the vote screen files"): screen files `roll-calls.json` (counted roll calls of the
  sitting Congress and the one before, once) and `member-votes/<candidate_id>.json` (positions by roll key, keyed by the
  candidate ID of the member's seat in `seats`; found by Bioguide ID). Registered in `publish/snapshot.py` and
  `site/functions/data/resolve.ts` (mirrored shard rules), types regenerated into `site/src/lib/screens.generated.ts`.
  Size note: a House member's file is about 50 bytes a vote; if nightly uploads grow too big, cut the window to the
  sitting Congress. Tests: `test_dbt_member_votes.py` (own roster world: real states, fixture votes). Not run locally.
- On the branch after that (commit "Add the Votes tab to the member page", site only): `site/src/lib/app-votes.ts` (+ test),
  `app-member.ts` (Votes tab open, money wrapped in a panel), `member.astro` (loads `member-votes/<id>.json` and
  `roll-calls.json` when the tab opens; pages 25 votes at a time). Tested here with a vitest shim and tsc on the lib
  files only; `astro check` and the Playwright spec run in CI. Absence reads "Did not vote", never a side.
- Next: the Bills tab (Decided view; needs `bills` published, Task 6) and story step 9 (needs the swipe rule, Task 7).
  Also: stage the Senate `amendment_to_document_number`; a Playwright spec for the Votes tab; the home page Door 2 text.
  Then bills published (Task 6), stage the Senate `amendment_to_document_number` for amendment keys.
- Wordings seen in the real files (kept for the next agent): the House spells one question many ways, so it is matched by
  pattern (concur about 15 spellings; veto override 3). The Senate prints generic questions; "On the Motion" is a concur
  vote only when its vote_title STARTS "Motion to Concur" or "Senate Concurs". The one en bloc Senate joint resolution
  is left out. Disapproval joint resolutions count as passage.
- Dec 9 fetch failures, for the record: a Senate vote file that was not well-formed XML, then a Call the Map checksum
  mismatch, both the publishers' files changing underneath us; the same code went green on rerun. `senate.save_vote`
  names the URL of a malformed file. Fetch still stops on one bad file; skipping with a loud log line is Craig's call.
- Job logs are readable from here: `gh api repos/craigSochocki/receipts-v2/actions/jobs/<job id>/logs`.
- A dry run without a PR: `gh api -X POST repos/craigSochocki/receipts-v2/actions/workflows/pipeline-nightly.yml/dispatches
  -f ref=<branch> -F 'inputs[dry_run]=true'`.
- Repo is not ruff-format clean at baseline: run `ruff check`, not `ruff format`, on existing files.
- Never guess a wording: the sandbox cannot reach clerk.house.gov or senate.gov.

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
member page and ledger, ask box. Votes tab on the member page is in. Not in: Bills tab, story 7/9 (placeholders), the verdict (step 11 links to `/receipts/app/verdict`, now the rating cards: five to start, then Keep swiping; ratings in localStorage; no member picker or result yet).
Craig's phone check of the app is still owed.

## Craig's working rules
Small PRs, stacked by base branch (no `gh stack`). Site-only PRs run site checks only. Real-data dry run only for PRs that
change fetching or the pipeline; ask Craig to merge only when green. Craig merges. Do not sit watching CI. One workstream
at a time. US spelling. Placeholder data is labeled. Flag anything not asked for. One design question at a time with a
visual. Never tune verdicts toward far-right authoritarian ends.

## Other open items
- Fetch step: Craig thinks it is a bottleneck on PR runs. It took 2m46s on 48189200527. Idea: skip Fetch on PRs that do
  not change fetching and rebuild from last night's raw files in R2. Not decided.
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
