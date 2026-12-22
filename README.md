# The Receipts v2

Every person in Congress, and the money behind them, from FEC filings.
A voter guide for 2028, built one layer at a time.

**[VISION.md](VISION.md) is the one document that explains this
project**: what it is, why it is being rebuilt, the principles, and
how it gets built. Read it first.

## Status

The site is live at https://receipts-v2.pages.dev .
Where the work stands lives in [HANDOFF.md](HANDOFF.md) — status
lives in that one file, not here. How the built system works, in
long form, is [docs/system.md](docs/system.md).

## Setup and commands

Python (the pipeline, from the repo root):

```sh
pip install -e '.[dev,pipeline]'
python3 -m fec.fetch_raw 2026 cn cm ccl   # fetch the named files for a cycle, with checksums
pytest                                    # the pipeline suite
ruff check .                              # lint (the repo is not ruff-format clean)

# after a local dbt build: preview each published table
python3 -m publish.preview pipeline/.build/receipts.duckdb
```

The nightly ("03 Nightly: build and publish data", 07:00 UTC)
builds and publishes everything; a dry run of any branch runs from
Actions or by dispatching that workflow with `dry_run=true`.
Exporters rerun by hand as `python3 -m exporters.<name>` and write
the committed files under `docs/` and `data/results/`.

The site (from `site/`):

```sh
npm ci
npm run dev        # local dev server
npm run check      # astro check
npm test           # vitest
npm run build      # production build
npm run smoke      # Playwright smoke tests
```

Checks: workflow 08 (ruff, mypy, pytest, exporter reproduction)
and workflow 09 (astro check, vitest, build, smoke) gate every PR;
which one runs is decided by `.github/scripts/touches.sh` — see
[CHANGE_MAP.md](CHANGE_MAP.md) for who owns what.

## Navigation

**Current guidance** — read these to work here:

- [VISION.md](VISION.md) — the brief: what this is and how it gets built
- [AGENTS.md](AGENTS.md) — the working rules
- [HANDOFF.md](HANDOFF.md) — where the work stands (the one status file)
- [CHANGE_MAP.md](CHANGE_MAP.md) — per surface: owners, generated
  files, checks, workflows

**Specs and designs** — what was decided, per piece:

- [SPEC.md](SPEC.md) — the product
- [ARCHITECTURE.md](ARCHITECTURE.md) — the target architecture
  (Dec 6, 2026; the code does not match it yet)
- [docs/system.md](docs/system.md) — the system as built, long form
- [docs/data-model.md](docs/data-model.md) — how the records link
- [BILLS_MODEL.md](BILLS_MODEL.md), [VERDICT.md](VERDICT.md),
  [RRL.md](RRL.md), [PLAIN_ENGLISH.md](PLAIN_ENGLISH.md),
  [READ_THE_FLOOR.md](READ_THE_FLOOR.md), [MATCHER.md](MATCHER.md) —
  the per-piece designs
- [CUTOVER.md](CUTOVER.md) — the public-launch checklist (waits on
  Craig's yes to each step)
- [MIGRATION.md](MIGRATION.md) — the v1 to v2 move

**History and audits** — the record of how it got here:

- [docs/decisions.md](docs/decisions.md) — the decision log
- [docs/plans/](docs/plans/) and
  [docs/superpowers/](docs/superpowers/) — dated build plans and specs
- [SLUDGE_AIPAC_AUDIT.md](SLUDGE_AIPAC_AUDIT.md) — the Dec 2026
  audit against Sludge/Track AIPAC figures

**Generated** — do not edit by hand:
[docs/](docs/) JSON exports and the `data/results/` match reports
(exporters; workflow 08 diffs them). The full generated-output list
is in [CHANGE_MAP.md](CHANGE_MAP.md). Each nightly run's page shows a
preview of every published table.

## Data ownership

- **The filings are the standard.** FEC filings are the source of
  truth; money is integer cents; no figure is ever adjusted to
  match v1 or anyone else.
- **Pins** live under `data/` (the 2026 FEC files and results; the
  three files too large for GitHub are held on the build machine,
  with their `SOURCE.md` notes, row counts and checksums committed
  in their place).
- **Raw downloads, the Parquet archive and the dated screen
  snapshots** live on R2 (`receipts-data`); the site serves the
  snapshots read-only at `/data`.
- **D1** holds the published tables for the ask box; its schema is
  generated from `pipeline/model/published.py`.
- v1 (github.com/craigSochocki/the-receipts) stays live as the
  reference while v2 is built.

## Rules for working here

See [AGENTS.md](AGENTS.md). The short version: one change per commit,
small pull requests, FEC filings are the source of truth, and no
difference from v1 is ever tuned away.
