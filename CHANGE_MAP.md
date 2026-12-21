# Change map

Where each surface lives: its owner files, the files generated from
them, the checks that guard them, and the workflows that run them.
Read this before changing anything that spans two places. Status is
in `HANDOFF.md`; the architecture is in `ARCHITECTURE.md`.

## Screens (what the site serves at /data)

- **Owner:** `pipeline/model/screens.py` (screen shapes),
  `pipeline/dbt/models/screens/` (the dbt models that build them).
- **Generated:** `site/src/lib/screens.generated.ts`
  (`python3 -m model.typescript`); the dated snapshot on R2, written
  by `pipeline/publish/snapshot.py`.
- **Mirror to keep in step:** `site/functions/data/resolve.ts`
  repeats snapshot.py's single-file map and shard families by hand;
  a screen the resolver does not know 404s even when published.
- **Before splitting screen types**, check `checker_fingerprint()` in
  `pipeline/publish/canonical.py`. It hashes the source of `model.screens`
  and `publish.check` plus the Pydantic version. Imported files are
  outside that hash. Include and test every extracted schema module
  before moving classes so edits invalidate cached validation.
- **Checks:** `pipeline/tests/test_screens.py`,
  `test_publish_snapshot.py` and `site/functions/data/resolve.test.ts`.
  The last two read `pipeline/tests/fixtures/shard_keys.json`. Changing
  that file triggers both PR checks (08 and 09).
- **Runs in:** workflow 03 (`pipeline-nightly.yml`).

## Fetches (raw data in)

- **Owner:** `pipeline/fec/fetch_raw.py` with the ownership map in
  `pipeline/fec/fetch_plan.py` (OWN/SHARED); other sources live in
  their own packages (`bills`, `lobbying`, `schedule`, `votes`,
  `polls`, `statements`, `districts`, `ideology`).
- **Generated:** raw downloads with checksums on R2; the fetch
  manifest each run compares against.
- **Checks:** `pipeline/tests/test_fetch_plan.py` and the per-source
  reader tests.
- **Runs in:** workflow 03 (nightly, 07:00 UTC); 04 `refresh.yml`
  (daily FEC files), 05 `refresh-pas2.yml` (weekly), 06:00 UTC
  `pipeline-crawls.yml` (campaign-site crawls),
  `closed-cycles-monthly.yml`. The nightly's `pull_request` path
  list is a third statement of fetch ownership — keep all three in
  step.

## Review decisions (the queue)

- **Owner:** `rules/seeds/review_proposals.csv` (what is asked) and
  `rules/seeds/review_decisions.csv` (what Craig answered), joined
  by `rules/models/review/`; the screen shape is `ReviewItem` in
  `pipeline/model/screens.py`.
- **Path:** the site review page writes calls through
  `site/functions/api/review/calls.ts` to D1's `review_calls` table;
  workflow 02 (`review-calls.yml`, 06:30 UTC) copies them back into
  `review_decisions.csv` via `pipeline/exporters/review_calls.py`.
  The page offers 10 seconds to undo. The API allows 30 seconds for
  slow connections. The exporter waits 60 seconds, pushes any seed
  changes, then marks calls copied. The 07:00 build applies decisions
  only while the proposals are unchanged.
- **Checks:** `site/functions/api/review/calls.test.ts`,
  `pipeline/tests/test_review_calls.py` and `test_dbt_review.py` share
  `pipeline/tests/fixtures/review_decision.json` in seed column order.

## Plain-English explainers

- **Owner:** `pipeline/explainers/` (`prompt.py`, `gates.py`,
  `batch.py`, `generate.py`, `produce.py`, `publish_screen.py`).
- **State:** `pipeline/explainers/state.py` owns the default run folder
  and ordered filenames for the cache, ledger, held rows and pending
  batch. Keep their order to preserve the bytes of each R2 record.
  `pipeline/publish/explainers.py` stores and restores the record.
  The nightly builds `explainers.json` from this state after dbt.
- **Deliberately not:** a `PUBLISHED` table or a published D1
  table — explainers are a rendering, never a fact source
  (PLAIN_ENGLISH.md). The one D1 exception is the review queue's
  working set, not the explainers themselves: held items,
  decisions, flags and queue events live in D1 tables written by
  `site/functions/api/review/queue.ts` and
  `site/functions/api/explainers/flag.ts`, absorbed by the nightly
  (`pipeline/explainers/queue.py`) and copied back to
  `rules/queue/record.csv` by
  `pipeline/exporters/explainer_queue.py`.
- **Checks:** `pipeline/tests/test_explainers_*.py`,
  `test_publish_explainers.py` (record bytes and round trip),
  `test_nightly_workflow.py` (paths, restore and submit gates).
- **Runs in:** workflow 03, as steps after the dbt build; submission
  needs `EXPLAINERS_SUBMIT=true` and never happens on PRs or dry runs.

## Exports (the tracked record in git)

- **Owner:** `pipeline/exporters/*.py`, one module per export.
- **Generated:** the committed files under `docs/` and the match
  reports under `data/results/`.
- **Checks:** workflow 08 (`checks.yml`) reruns every exporter and
  fails on any diff in `docs/` or the match reports.
- **Runs in:** 08 on PRs; 04/05 refresh some of them on schedule.

## The five meanings of "publish"

1. **Tracked exports** — exporters write files committed to git
   (above). Git is the store; CI diffs them.
2. **Published tables** — `pipeline/model/published.py`'s `PUBLISHED`
   list, built by `pipeline/dbt/models/published/` into the Parquet
   archive. Adding a table here also enrolls it in D1 (next item).
3. **D1** — `pipeline/d1/schema.sql` and
   `site/functions/api/views.json`, both generated from `PUBLISHED`
   by `python3 -m model.d1`; loaded nightly for the ask box.
   Guarded by `test_d1_schema.py` and `test_dbt_ask_samples.py`.
4. **Screen files** — the dbt screen models' JSON, written as a
   dated, immutable R2 snapshot by `pipeline/publish/` and served
   read-only by the Pages Function.
5. **The explainer screen** — `explainers.json`, built post-dbt from
   the explainer state record (above). The one screen that is not a
   dbt model and never a fact source.

## Generated files: source, regeneration, equality check

| Committed output | Source | Regenerate | Checked by |
| --- | --- | --- | --- |
| `site/src/lib/screens.generated.ts` | `pipeline/model/screens.py` | `python3 -m model.typescript` | `test_screens.py` |
| `pipeline/d1/schema.sql` | `pipeline/model/published.py` | `python3 -m model.d1` | `test_d1_schema.py` |
| `site/functions/api/views.json` | `pipeline/model/published.py` | `python3 -m model.d1 views` | `test_d1_schema.py` |
| `pipeline/dbt/models/published/_contracts.yml` | `pipeline/model/published.py` | `python3 -m model.dbt_contracts` | `test_dbt_contracts.py` |
| `docs/` exports, `data/results/` match reports | `pipeline/exporters/*.py` | `python3 -m exporters.<name>` | workflow 08 diff step |
| `site/package-lock.json` | `site/package.json` | `npm install` in `site/` | site build (workflow 09) |

## Workflows

01 `pipeline-crawls.yml` (06:00 UTC) · 02 `review-calls.yml`
(06:30 UTC) · 03 `pipeline-nightly.yml` (07:00 UTC) ·
04 `refresh.yml` · 05 `refresh-pas2.yml` ·
06 `closed-cycles-monthly.yml` · 07 `match-review.yml` ·
08 `checks.yml` (PR code checks) · 09 `site.yml` (PR site build) ·
10 `pr-closed-cleanup.yml` · 11 `ask-eval.yml` (manual). Display
numbers and file names do not always match; this list is the index.
