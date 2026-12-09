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

- Branch `claude/receipts-handoff-ddedzi` (Craig's PR): adds the temporary audit model `roll_call_questions`
  (`pipeline/dbt/models/audit/`) and a log step "Show the roll-call question wordings" in `pipeline-nightly.yml`.
  Run 48189200527 is GREEN. Job logs ARE readable from here:
  `gh api repos/craigSochocki/receipts-v2/actions/jobs/<job id>/logs` (job id from `.../runs/<run id>/jobs`).
  Later runs on the branch (48190638508, 48189034602) were still going at handoff.
- House wordings found (115th-119th, count of roll calls). The House prints the same question with two vote types
  (YEA-AND-NAY, RECORDED VOTE, and 2/3 versions under suspension), so match on the question, not the type:
  - passage: "On Passage" (599 + 127); "On Motion to Suspend the Rules and Pass" (534 + 6) and "..., as Amended" (569 + 9)
  - concur: "On Motion to Concur in the Senate Amendment" (12), "... with an Amendment" (10), "On Motion to Suspend the
    Rules and Concur in the Senate Amendment" (22), "On Motion to Concur in the Senate Adt to the House Adt to the
    Senate Adt" (4)
  - conference report: "On Agreeing to the Conference Report" (9)
  - veto override: "Passage, Objections of the President To The Contrary Notwithstanding" (9)
  - amendment: "On Agreeing to the Amendment" (1249 + 225); its document is sometimes an H RES (a rule's amendment),
    and the title is often null, so amendment keys need the bill it amends (Task 4 amendments)
  - out by choice 2: Ordering the Previous Question, Agreeing to the Resolution (rules), Recommit, Journal, Adjourn,
    Table, Speaker, Call of the House, Instruct Conferees, Refer, Discharge, Commit
  - UNSETTLED: "On Motion to Suspend the Rules and Agree" (49 + 6) and "..., as Amended" (37 + 4) are used for simple
    and concurrent resolutions (example H RES 1299, a House concurrence resolution). Choice 2 leaves simple
    resolutions out; ask Craig only if a bill or joint resolution shows up under these.
- Rest of the House table (151 rows total; Craig pasted it): more spellings, so match by pattern, not exact string:
  - concur: any question with "Concur" or "Concurring" and "Senate Am" (Amdt, Amendment, Amendments, "Adt to the House
    Adt", "with Amdt Specified in Section 4(a)...", "(Divisions ...)"); about 15 variants, mostly 1-4 roll calls.
    Out: "Disagree to the Senate Amendments and Request a Conference".
  - conference report: "On Agreeing to the Conference Report" and "Suspend the Rules and Agree to the Conference
    Report". Out: Recommit Conference Report, Closing Portions, go to Conference, Instruct Conferees.
  - veto: three spellings, all contain "Objections of the President" (one reads "Not Withstanding").
  - amendment: "On Agreeing to the Amendment", "... as Modified", and named ones ("On Agreeing to the Buck of Colorado
    Amendment to the Title", "Massie of Kentucky..."). Out: Article/Title of the Resolution, "Retaining Title/Division".
  - "Suspend the Rules and Pass Certain Bills" (and "... and Concur in ...") have document MOTION, no bill key: out
    until a bill key exists. "Suspend the Rules and Agree" documents are all H RES / H CON RES: out (settled).
  - so the rule needs the document type too: only hr, s, hjres, sjres count (simple and concurrent resolutions out).
- Senate rows (chamber S) are generic: question is "On Passage of the Bill" (104), "On the Joint Resolution" (105),
  "On the Conference Report" (8), "On Overriding the Veto" (12), "On the Amendment" (467), "On the Motion" (284),
  "On the Resolution" (22), "On the Concurrent Resolution" (11), plus cloture, nomination, motion to proceed,
  table, discharge, etc. (out). Clear in: Passage of the Bill, the Joint Resolution, Conference Report, Overriding
  the Veto. UNSETTLED: "On the Motion" may hold "motion to concur in the House amendment" and "On the Amendment"
  may hold non-bill amendments; the title tells which. The Senate's vote_question_text is NOT staged, vote_title is.
  Added a second audit model `senate_motion_titles` (log step "Show the Senate motion titles") to read the titles;
  read its output from the next run's log before writing the Senate side of the rule.
  First run: every "On the Amendment" title is "<senator> Amdt. No. N" (467 votes, so all are named amendments), and
  many have a NULL document, so the bill an amendment amends is not staged: stage the Senate file's
  amendment_to_document_number for amendment keys. The 150-row limit hid the "On the Motion" and "On the Joint
  Resolution" titles; the model now collapses amendments to one row (with a no_document count), so rerun and read those.
- Next: read the senate_motion_titles table, write the swipe-kind rule from these strings, show Craig the in/out list, then build
  Task 6 in small PRs: 1. `roll_calls` with `swipe_kind` and `bill_key` (remove the audit model and log step there);
  2. `votes` and `bills` published tables and their blocking checks; 3. amendment keys.
- Dec 9: the dry run's Fetch failed twice (48193528698, attempts 1 and 2) on a Senate vote file that is not
  well-formed XML (`mismatched tag: line 33, column 2`), so it is a standing bad file, not a glitch. The error did not
  name it; the next commit makes `senate.save_vote` name the URL. Read the URL from the next failure, open it,
  and decide with Craig whether to skip that one file (logged loudly, never silently) or wait for the Senate to fix it.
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
member page and ledger, ask box. Not in: member Votes tab, Bills tab, story 7/9/11 (placeholders), verdict.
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
