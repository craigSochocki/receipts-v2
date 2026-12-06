# Repo Reshape and Pipeline Skeleton Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the Python code into `pipeline/` with no behavior change (build step 1), then stand up a nightly dbt on DuckDB pipeline for House money whose checks block publish (build step 2).

**Architecture:** Step 1 is renames plus the few path edits the renames force; `site/`, `data/` and `docs/` stay where they are, so the site build and the Cloudflare Pages settings don't change. Step 2 adds a raw fetch with checksums (Python), dataclasses that define the published tables and generate the dbt contracts, shared CSV seeds for constants, a dbt project in `pipeline/dbt/` (staging, then published), and a `rules/` dbt package holding one SQL file per bloc rule with its lists as seeds. The existing exporters keep writing `docs/` untouched; the skeleton runs beside them until step 3 replaces them.

**Tech Stack:** Python 3.12, dbt-core with dbt-duckdb, DuckDB, pytest, GitHub Actions, Astro (unchanged).

**Spec:** [ARCHITECTURE.md](../../ARCHITECTURE.md) (PR 7), with [VISION.md](../../VISION.md), [SPEC.md](../../SPEC.md) and [AGENTS.md](../../AGENTS.md).

## Open choices

Each has a default, marked "lean", that the tasks are written to. Change a default before its task starts; the task names it.

1. **Decided Dec 6 (Craig: "Lock it"): dataclasses as the schema, constants defined once.** Plain frozen dataclasses, as `fec/` uses today, define each published table; a generate step writes the dbt contracts from them (Task 9a), and later the site's TypeScript types. Constants such as committee IDs and code lists live once, in CSV seeds under `rules/seeds/` that both Python and dbt read (Task 12a). SQL does the set logic (totals, bloc rules); per-item logic such as display names and fuzzy matching stays Python.
2. **Where `pyproject.toml` lives.** Lean: the repo root, with the packages under `pipeline/`, so every command still runs from the root the way it does today. Alternative: `pipeline/pyproject.toml`, which means `cd pipeline` and a new path to `data/` in every command. Task 2.
3. **`data/` and `docs/` stay at the root.** Lean: yes. `site/` imports `../../../docs/*.json` and `fec/files.py` builds `data/fec/...` paths from the working directory; both keep working untouched. Step 3 retires `docs/` as the contract anyway. Task 2.
4. **When `rules/` and `worker/` appear.** Lean: each folder arrives with its first real file (`rules/` in Task 12a, `worker/` in step 4), not as empty placeholders now. The hand-approved name and match overrides stay Python dicts until the code that reads them moves to dbt. Task 2.
5. **What "each member's total equals FEC's committee total" compares.** Lean: per committee, the sum of itemized individual contributions (memo rows out) against the "itemized individual contributions" figure in FEC's committee summary file, rolled up to the member. That file (`committee_summary_2026.csv`) could not be checked from here; Task 5 confirms it. Alternative: total receipts against `webl`, which proves the joins but not the rows. Real filings may not match to the cent (coverage dates, amendments, refunds), so Task 11 measures the gap first and Craig decides before the check turns on.
6. **Which committees count as the member's.** Lean: every committee the linkage file ties to the candidate with designation P (principal) or A (authorized); J (joint fundraising) is out. Task 10.
7. **"Member" in the skeleton.** Lean: every 2026 House candidate, challengers included, keyed by FEC candidate ID, because the Bioguide crosswalk isn't built. Task 10.
8. **Where the nightly job runs.** Lean: a GitHub-hosted runner. The individual contributions file is 39 million rows and a runner has roughly 14 GB free, so Task 15 measures disk and time on the first run; the fallback is a self-hosted runner on the build machine.
9. **Blocs in the skeleton.** Lean: committee donors only, with two rules: AIPAC by listed committee ID, and corporate PAC by committee and organization type, mirroring `Committee.is_corporate_pac`. AIPAC earmarks, UDP independent spending and employer matching for individuals come later. Task 13.
10. **How `rules/` plugs into dbt.** Lean: `rules/` is its own small dbt package, pulled in with `packages.yml` as `local: ../../rules`, which dbt supports directly. Alternative: point `model-paths` outside the project, which dbt doesn't document. Task 13.
11. **This plan's own path.** `docs/` is the exported-JSON folder, so this file could live in a top-level `plans/` instead. Left in `docs/plans/` as asked.

## Global Constraints

- Python `>=3.12`; every dependency pinned with `==`, like the existing dev extras.
- Money is integer cents. Never a float: parse amounts as `DECIMAL(14,2)` (or `Decimal` in Python) and multiply by 100.
- Every core row keeps its FEC source ID (`SUB_ID`) as `source_id`, plus `source_file` (the registry key, such as `indiv`).
- FEC bulk files are pipe-delimited with no header and no quoting; a `"` inside a name is data.
- One change per commit, named for what it does. Docs move with the code: a commit that changes what exists updates README status (and any doc naming a moved path) in the same commit.
- Commands run from the repo root.
- CI keeps running `pytest -m "not local_pin"`; the `local_pin` marker stays.
- The exporters' byte-identical rerun check stays in force through both steps.
- Nothing in this plan writes to R2 or D1. Where they would come in, the plan says "step 3".
- Every constant that both Python and dbt use (committee IDs, bloc lists, code lists) is written once, in a CSV under `rules/seeds/`, and read from there by both.
- The published tables' schema is the dataclasses in `pipeline/model/published.py`; the dbt contracts are generated from them, never edited by hand.
- Legible code, sparse comments, Clean Code; US spelling; no em-dashes.
- Nothing merges without Craig's go-ahead.

## Review Focus

1. **Refunds and memo rows.** A negative amount (a refund) counts as filed; a memo row (`MEMO_CD = X`) stays in the contributions table but is left out of totals. Pinned in Task 12.
2. **One committee, two candidates; one candidate, two committees.** A candidate's total sums each linked P or A committee once; a J committee never counts. Pinned in Task 10.
3. **A candidate with no money yet.** Their totals are null, not 0, so the site can show dashes (SPEC.md's empty state). A committee with itemized rows but no summary row fails the check. Pinned in Task 12.
4. **Amounts with cents.** `2500.50` becomes `250050` exactly. Pinned in Task 9.
5. **A double quote in a name.** `O"BRIEN, PAT` reads as one field, not a broken row. Pinned in Task 9.

---

# Step 1: Reshape the repo

## File structure after step 1

| Path | Was | Notes |
| --- | --- | --- |
| `pipeline/fec/` | `fec/` | package name unchanged |
| `pipeline/results/` | `results/` | package name unchanged |
| `pipeline/exporters/` | `exporters/` | package name unchanged |
| `pipeline/tests/` | `tests/` | |
| `site/` | `site/` | unchanged |
| `data/`, `docs/`, `assets/` | same | unchanged |
| `pyproject.toml` | same | points at `pipeline/` |

### Task 1: Record the before state

Nothing is committed; the files are the yardstick for Tasks 2 to 4.

- [ ] **Step 1:** On master, run `pip install -e '.[dev]'`, then `pytest -m "not local_pin" -q | tail -1 > /tmp/before-pytest.txt`. Expected: a line like `N passed, M deselected`.
- [ ] **Step 2:** Run `cd site && npm ci && npm run build && cd ..`, then `(cd site/dist && find . -type f -exec sha256sum {} + | sort -k2) > /tmp/before-dist.txt`.
- [ ] **Step 3:** On the build machine only, run `pytest -m local_pin -q | tail -1 > /tmp/before-local-pin.txt`.

### Task 2: Move the Python into `pipeline/`

**Files:**
- Move: `fec/`, `results/`, `exporters/`, `tests/` to `pipeline/` with `git mv`
- Modify: every `Path(__file__).parent.parent` (11 in the packages, 2 in tests) to `Path(__file__).parents[2]`
- Modify: `pyproject.toml`
- Modify: `README.md`, `MATCHER.md`, `ARCHITECTURE.md` (paths and status)

**Interfaces:**
- Produces: imports unchanged (`from fec.files import FILES`); commands unchanged (`python3 -m fec.refresh cm 2026`, `python3 -m exporters.money`) once the package is installed or `PYTHONPATH=pipeline` is set.

- [ ] **Step 1: Move**

```bash
mkdir pipeline
git mv fec results exporters tests pipeline/
```

- [ ] **Step 2: Run the tests to see them fail.** Run `pytest -q`. Expected: collection errors (no tests found, or `ModuleNotFoundError: fec`).

- [ ] **Step 3: Point the config at `pipeline/`.** In `pyproject.toml`:

```toml
[tool.setuptools]
package-dir = {"" = "pipeline"}
packages = ["fec", "results", "exporters"]

[tool.mypy]
files = "pipeline/fec,pipeline/results,pipeline/exporters"
mypy_path = "pipeline"

[tool.pytest.ini_options]
pythonpath = ["pipeline"]
testpaths = ["pipeline/tests"]
```

- [ ] **Step 4: Fix the repo-root lookups.** `grep -rln "parent.parent" pipeline` lists the files; change each `Path(__file__).parent.parent` to `Path(__file__).parents[2]`. The cwd-relative paths in `fec/files.py` and `results/files.py` stay as they are.

- [ ] **Step 5: Reinstall and verify.** Run `pip install -e '.[dev]' && ruff check . && mypy && pytest -m "not local_pin" -q | tail -1`. Expected: ruff and mypy clean; the pytest line equals `/tmp/before-pytest.txt`.

- [ ] **Step 6: Exporters still byte-identical.**

```bash
for exporter in sources committee_types candidates linkages money spotlights roster results vocabularies; do
  python3 -m "exporters.$exporter"
done
git diff --exit-code docs/ data/results/2026/general/match-report.md data/results/2026/primary/mi/match-report.md
```

Expected: exit 0, no diff.

- [ ] **Step 7: Build machine.** `pytest -m local_pin -q | tail -1` equals `/tmp/before-local-pin.txt`.

- [ ] **Step 8: Docs.** Update the paths in MATCHER.md (`pipeline/results/matcher.py`, and so on). In README, add one line under Status: the pipeline code lives in `pipeline/`, commands still run from the root. In ARCHITECTURE.md, replace "Moving the repo into ... is a later step of its own" with what now exists.

- [ ] **Step 9: Commit.** `git diff -M --stat --cached` shows renames plus the small edits above and nothing else.

```bash
git commit -m "Move the Python pipeline into pipeline/"
```

**Done when:** pytest count unchanged, exporters byte-identical, `git log --follow pipeline/fec/files.py` shows the old history.

### Task 3: Keep the workflows running

**Files:**
- Modify: `.github/workflows/refresh.yml`, `refresh-pas2.yml`, `match-review.yml`

`checks.yml` needs no change: it runs `pip install -e '.[dev]'`, which now maps the packages. The three refresh workflows run `python3 -m ...` without installing, so each job gets the path at job level:

```yaml
jobs:
  refresh:
    runs-on: ubuntu-latest
    env:
      PYTHONPATH: pipeline
```

- [ ] **Step 1:** Add that `env` block to the one job in each of the three files.
- [ ] **Step 2: Verify locally.** With a clean shell (no editable install: `pip uninstall -y receipts-v2`), run `PYTHONPATH=pipeline python3 -c "import fec.refresh, exporters.sources, exporters.update_match_issue"`. Expected: no error. Then run each workflow's exporter lines with `PYTHONPATH=pipeline` and confirm `git diff --exit-code docs/`.
- [ ] **Step 3: Commit.** `git commit -m "ci: point the refresh workflows at pipeline/"`.

**Done when:** after merge, Craig runs "Refresh FEC data" by hand (Actions, Run workflow) and it ends green with either "unchanged" lines or a data commit.

### Task 4: Prove the site didn't change

No files change.

- [ ] **Step 1:** Rebuild: `cd site && npm ci && npm run check && npm test && npm run build && cd ..`.
- [ ] **Step 2:** `(cd site/dist && find . -type f -exec sha256sum {} + | sort -k2) | diff /tmp/before-dist.txt -`. Expected: no output. If only hashed asset names differ, diff the HTML of every page with the asset names normalized; any other difference stops the task.
- [ ] **Step 3:** `sha256sum site/public/prototype/index.html site/dist/prototype/index.html`. Expected: the same hash twice.
- [ ] **Step 4:** `cd site && npx playwright install chromium && npm run smoke`. Expected: all smoke tests pass. (Headless browsers can't install in Claude's sandbox; there, CI's `site` job is the proof.)
- [ ] **Step 5: Cloudflare Pages.** The build settings live in the Pages dashboard, not the repo. Because `site/` didn't move, they stay right as long as they read root directory `site`, build command `npm run build`, output `dist`. Craig confirms that once in the dashboard, then opens the branch preview's `/prototype/` on his phone and compares it with production.

**Done when:** dist hashes match, the prototype file is byte-identical, smoke tests pass in CI, and the preview looks the same on Craig's phone.

---

# Step 2: Pipeline skeleton

## File structure after step 2

```
pipeline/
  fec/fetch_raw.py            raw download + checksum manifest (Python, fetch only)
  fec/files.py                + committee_summary entry
  fec/seeds.py                reads the shared CSV seeds
  model/published.py          one dataclass per published table
  model/dbt_contracts.py      writes the dbt contracts from those classes
  dbt/
    dbt_project.yml
    profiles.yml
    packages.yml              local: ../../rules
    models/staging/           one model per source file
    models/published/         house_committees, house_contributions,
                              house_candidate_totals, donor_blocs,
                              house_candidate_bloc_money
    models/audit/             member_total_gap (not published)
    tests/                    the publish-blocking singular tests
  tests/
    fixtures/raw/2026/...     tiny raw files, same layout as data/fec
    dbt_runner.py             runs dbt against a raw folder
    test_fetch_raw.py, test_dbt_*.py
rules/
  dbt_project.yml
  models/blocs/aipac.sql, corporate_pac.sql
  seeds/named_committees.csv, corporate_pac_codes.csv, bloc_overlaps_allowed.csv
.github/workflows/pipeline-nightly.yml
```

The raw folder layout is `{raw_dir}/{cycle}/{key}/{file}`, the same layout as `data/fec/`. So on the build machine `RECEIPTS_RAW_DIR=data/fec` runs the pipeline on the existing pins, and in Actions it runs on a fresh fetch.

### Task 5: Register the committee summary file

**Files:**
- Modify: `pipeline/fec/files.py`
- Test: `pipeline/tests/test_files.py` (new)

**Interfaces:**
- Produces: `DIRECT_FILES["committee_summary"]`, a `DirectFecFile` with `file_name="committee_summary_2026.csv"`.

- [ ] **Step 1: Confirm the file exists.** `curl -sI https://www.fec.gov/files/bulk-downloads/2026/committee_summary_2026.csv` returns 200, and its header row has a committee ID column and an itemized individual contributions column (expected names `CMTE_ID`, `INDV_ITEM_CONTB`). If either is missing, stop and take open choice 5 back to Craig.
- [ ] **Step 2: Failing test**

```python
def test_committee_summary_is_registered():
    entry = DIRECT_FILES["committee_summary"]
    assert entry.url(2026) == "https://www.fec.gov/files/bulk-downloads/2026/committee_summary_2026.csv"
    assert entry.pinned_path(2026) == Path("data/fec/2026/committee_summary/committee_summary_2026.csv")
```

- [ ] **Step 3:** Run `pytest pipeline/tests/test_files.py -v`. Expected: FAIL with `KeyError: 'committee_summary'`.
- [ ] **Step 4:** Add the entry, title "Committee summary, all committees".
- [ ] **Step 5:** Run the test. Expected: PASS.
- [ ] **Step 6: Commit.** `git commit -m "Register FEC's committee summary file"`.

### Task 6: Fetch raw files with a checksum manifest

**Files:**
- Create: `pipeline/fec/fetch_raw.py`
- Modify: `.gitignore` (add `pipeline/.raw/`, `pipeline/.build/`)
- Test: `pipeline/tests/test_fetch_raw.py`

**Interfaces:**
- Consumes: `FILES`, `DIRECT_FILES` from `fec.files`; `fingerprint(path) -> str` and `download_inner(fec_file, cycle, folder) -> Path` from `fec.refresh`.
- Produces:
  - `@dataclass(frozen=True) class RawFile: key: str; url: str; path: str; sha256: str; rows: int; bytes: int`
  - `fetch_raw(keys: list[str], cycle: int, raw_dir: Path) -> list[RawFile]`: downloads each key into `{raw_dir}/{cycle}/{key}/{file}` and writes `{raw_dir}/manifest.json` as `{"cycle": 2026, "fetched_at": "<iso>", "files": [RawFile as dict, ...]}`.
  - CLI: `python3 -m fec.fetch_raw 2026 cn cm ccl webl committee_summary pas2 indiv [--raw-dir pipeline/.raw]`.

This never commits to git; that stays `fec.refresh`'s job. Step 3 uploads `raw_dir` to R2.

- [ ] **Step 1: Failing tests.** Monkeypatch `urllib.request.urlopen` to serve a zip built in `tmp_path` (for `cn`) and a plain CSV (for `committee_summary`).

```python
def test_fetch_raw_lays_files_out_like_data_fec(tmp_path, fake_fec):
    fetch_raw(["cn", "committee_summary"], 2026, tmp_path)
    assert (tmp_path / "2026/cn/cn.txt").read_text() == fake_fec.cn_text
    assert (tmp_path / "2026/committee_summary/committee_summary_2026.csv").exists()

def test_manifest_records_checksum_and_rows(tmp_path, fake_fec):
    fetch_raw(["cn"], 2026, tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    [cn] = manifest["files"]
    assert cn["sha256"] == hashlib.sha256(fake_fec.cn_text.encode()).hexdigest()
    assert cn["rows"] == 2
    assert cn["url"] == "https://www.fec.gov/files/bulk-downloads/2026/cn26.zip"
```

- [ ] **Step 2:** `pytest pipeline/tests/test_fetch_raw.py -v`. Expected: FAIL, module not found.
- [ ] **Step 3: Implement.** Zipped keys go through `download_inner` into a temp folder, then move into place; direct keys stream with `shutil.copyfileobj`. Delete each zip as soon as its file is extracted (the `indiv` zip is several GB). Rows are counted by lines, as `fec.refresh` does.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Fetch raw FEC files with a checksum manifest"`.

### Task 7: dbt project scaffold and test harness

**Files:**
- Modify: `pyproject.toml` (new extra `pipeline = ["dbt-core==…", "dbt-duckdb==…", "duckdb==…"]`, latest stable versions at execution, pinned; new pytest marker `dbt: runs dbt build on fixtures`)
- Create: `pipeline/dbt/dbt_project.yml`, `pipeline/dbt/profiles.yml`
- Create: `pipeline/tests/dbt_runner.py`, `pipeline/tests/test_dbt_project.py`

**Interfaces:**
- Produces:
  - dbt project `receipts`, profile `receipts`, DuckDB file at `env_var('RECEIPTS_DUCKDB', 'pipeline/.build/receipts.duckdb')`; raw folder read from `env_var('RECEIPTS_RAW_DIR')`; Parquet out to `env_var('RECEIPTS_OUT_DIR', 'pipeline/.build/published')`; `var('cycle', 2026)`.
  - `run_dbt(raw_dir: Path, work_dir: Path, *args: str) -> subprocess.CompletedProcess` runs `dbt <args> --project-dir pipeline/dbt --profiles-dir pipeline/dbt` with the three env vars pointed into `work_dir`.
  - `query(work_dir: Path, sql: str) -> list[tuple]` reads the DuckDB file.
  - pytest fixture `built(tmp_path)` that runs `dbt deps` then `dbt build` on `pipeline/tests/fixtures/raw` and returns the work dir.

- [ ] **Step 1: Failing test.** `test_dbt_parses`: `run_dbt(FIXTURES, tmp_path, "parse").returncode == 0`.
- [ ] **Step 2:** Run it. Expected: FAIL (no project).
- [ ] **Step 3:** Write the two YAML files and the runner.
- [ ] **Step 4:** `pip install -e '.[dev,pipeline]' && pytest -m dbt -v`. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Scaffold the dbt project on DuckDB"`.

### Task 8: Fixtures

**Files:**
- Create: `pipeline/tests/fixtures/raw/2026/{cn,cm,ccl,webl,committee_summary,pas2,indiv}/…` in the real file names, a handful of rows each, every name a placeholder (`PLACEHOLDER, ALEX`).

The fixture world, which later tasks' assertions rely on:

| Thing | Rows |
| --- | --- |
| House candidate `H6XX01001` | principal committee `C90000001` (P) and authorized `C90000002` (A) |
| House candidate `H6XX02002` | principal `C90000003` (P), no contributions, no summary row |
| House candidate `H6XX03003` | principal `C90000004` (P), shares joint committee `C90000009` (J) with `H6XX01001` |
| Senate candidate `S6XX00001` | principal `C90000005` (P), excluded from every House model |
| AIPAC | `C00797670`, nonconnected PAC |
| Corporate PAC | `C90000101`, type Q, organization C |
| indiv rows (6) | to `C90000001`: `2500.50` from `O"BRIEN, PAT`, `-100` (refund), a memo row of `500` (`MEMO_CD X`); to `C90000002`: `300`; to `C90000009`: `1000`; to `C90000005`: `700` |
| pas2 rows (24K) | AIPAC to `H6XX01001` `5000`; corporate PAC to `H6XX01001` `1000` and to `H6XX03003` `2000` |
| committee summary | `C90000001` itemized individual `2400.50`; `C90000002` `300`; `C90000004` `0` |

- [ ] **Step 1:** Write the files, pipe-delimited, no header (the committee summary CSV keeps FEC's header).
- [ ] **Step 2: Commit.** `git commit -m "Add a tiny FEC fixture world for the pipeline tests"`.

### Task 9: Staging models

**Files:**
- Create: `pipeline/dbt/models/staging/_sources.yml`, `_staging.yml` (tests), one model per source below
- Test: `pipeline/tests/test_dbt_staging.py`

Sources read with `read_csv('{raw}/{cycle}/indiv/itcont.txt', delim='|', header=false, quote='', escape='', columns={...})`, every column as text, then cast explicitly.

| Model | From | Columns kept (FEC position) |
| --- | --- | --- |
| `stg_fec__candidates` | `cn` | `candidate_id` (0), `name` (1), `party` (2), `election_year` (3), `office_state` (4), `office` (5), `district` (6) |
| `stg_fec__committees` | `cm` | `committee_id` (0), `name` (1), `committee_type` (9), `designation` (8), `organization_type` (12) |
| `stg_fec__linkages` | `ccl` | `candidate_id` (0), `candidate_election_year` (1), `fec_election_year` (2), `committee_id` (3), `committee_type` (4), `designation` (5), `linkage_id` (6) |
| `stg_fec__individual_contributions` | `indiv` | `committee_id` (0), `transaction_type` (5), `image_number` (4), `contributor_name` (7), `city` (8), `state` (9), `zip_code` (10), `employer` (11), `occupation` (12), `contribution_date` (13, `MMDDYYYY`), `amount_cents` (14), `other_id` (15), `is_memo` (18 = `X`), `memo_text` (19), `source_id` (20) |
| `stg_fec__committee_contributions` | `pas2` | `committee_id` (0), `transaction_type` (5), `image_number` (4), `contribution_date` (13), `amount_cents` (14), `other_id` (15), `candidate_id` (16), `is_memo` (19), `source_id` (21) |
| `stg_fec__committee_summaries` | `committee_summary` | `committee_id`, `individual_itemized_cents`, `coverage_end_date` (header names confirmed in Task 5) |
| `stg_fec__candidate_summaries` | `webl` | `candidate_id` (0), `total_receipts_cents` (5), `individual_contributions_cents` (17), `coverage_end_date` (27) |

Each model adds `source_file` (the registry key). `amount_cents` is `CAST(CAST(x AS DECIMAL(14,2)) * 100 AS BIGINT)`.

- [ ] **Step 1: Failing tests**

```python
def test_amounts_are_exact_cents(built):
    rows = query(built, "select amount_cents from stg_fec__individual_contributions where committee_id = 'C90000001' order by amount_cents")
    assert [r[0] for r in rows] == [-10000, 50000, 250050]

def test_a_quote_in_a_name_is_data(built):
    [(name,)] = query(built, "select contributor_name from stg_fec__individual_contributions where contributor_name like 'O%BRIEN%'")
    assert name == 'O"BRIEN, PAT'

def test_staging_keeps_every_row(built):
    assert query(built, "select count(*) from stg_fec__individual_contributions") == [(6,)]
```

In `_staging.yml`: `not_null` on every key column; `not_null` on `source_id` in both contribution models.

- [ ] **Step 2:** `pytest pipeline/tests/test_dbt_staging.py -v`. Expected: FAIL.
- [ ] **Step 3:** Write the models.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Stage the FEC files for House money"`.

### Task 9a: Published tables as dataclasses, contracts generated

**Files:**
- Create: `pipeline/model/__init__.py`, `pipeline/model/published.py`, `pipeline/model/dbt_contracts.py`
- Create (generated, committed): `pipeline/dbt/models/published/_contracts.yml`
- Modify: `pyproject.toml` (add `model` to `packages`)
- Test: `pipeline/tests/test_dbt_contracts.py`

**Interfaces:**
- Produces:
  - In `model/published.py`, one `@dataclass(frozen=True)` per published table, fields in column order, typed with `str`, `int`, `bool`, `date`, and `X | None` for nullable: `HouseCommittee`, `HouseContribution`, `HouseCandidateTotals`, `DonorBloc`, `CandidateBlocMoney`. Field names are exactly the column names in Tasks 10, 12 and 13. Money fields end in `_cents` and are `int`.
  - `PUBLISHED: dict[str, type]` maps dbt model name to class.
  - `contracts_yaml(published: dict[str, type]) -> str` in `model/dbt_contracts.py`, reading fields with `dataclasses.fields` and `typing.get_type_hints` (no new dependency; a Pydantic `TypeAdapter` is allowed here only if the TypeScript step later wants it): a dbt properties file where each model has `config: {contract: {enforced: true}}` and each column its `data_type` (`str` to `varchar`, `int` to `bigint`, `bool` to `boolean`, `date` to `date`) plus a `not_null` test unless the field is optional.
  - CLI: `python3 -m model.dbt_contracts > pipeline/dbt/models/published/_contracts.yml`.

- [ ] **Step 1: Failing tests**

```python
def test_optional_fields_are_nullable_and_others_not():
    yaml = safe_load(contracts_yaml({"house_candidate_totals": HouseCandidateTotals}))
    [model] = yaml["models"]
    tests = {c["name"]: c.get("data_tests", []) for c in model["columns"]}
    assert tests["candidate_id"] == ["not_null"]
    assert tests["individual_itemized_cents"] == []

def test_committed_contracts_match_the_classes():
    committed = Path("pipeline/dbt/models/published/_contracts.yml").read_text()
    assert committed == contracts_yaml(PUBLISHED)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the classes and the generator; generate and commit `_contracts.yml`. Tests and descriptions that aren't about types (such as `unique` on `source_id`) stay in `_published.yml`.
- [ ] **Step 4:** Run. Expected: PASS. From Task 10 on, a published model whose columns don't match its class fails `dbt build` with a contract error.
- [ ] **Step 5: Commit.** `git commit -m "Define the published tables as dataclasses and generate their dbt contracts"`.

### Task 10: House committees and contributions

**Files:**
- Create: `pipeline/dbt/models/published/house_committees.sql`, `house_contributions.sql`, `_published.yml`
- Test: `pipeline/tests/test_dbt_house.py`

**Interfaces:**
- Produces:
  - `house_committees`: `candidate_id`, `committee_id`, `designation`. 2026 House candidates (`office = 'H'`, `candidate_election_year = var('cycle')`) and their P and A linkages (open choices 6 and 7).
  - `house_contributions`, one row per filed contribution to a House candidate: `source_id`, `source_file`, `candidate_id`, `committee_id` (receiving), `donor_kind` (`individual` or `committee`), `donor_committee_id` (committee rows only), `contributor_name`, `employer`, `contribution_date`, `amount_cents`, `is_memo`, `image_number`. Individual rows join through `house_committees` on the receiving committee; committee rows are pas2 types `24K` and `24Z` with a House `candidate_id`, where pas2's `committee_id` is the giver (`donor_committee_id`) and its `other_id` is the receiving committee.
  - Both materialize as `external` Parquet in `RECEIPTS_OUT_DIR`.

- [ ] **Step 1: Failing tests**

```python
def test_joint_and_senate_committees_are_out(built):
    committees = {r[0] for r in query(built, "select distinct committee_id from house_contributions")}
    assert "C90000009" not in committees and "C90000005" not in committees

def test_two_committees_one_candidate(built):
    [(n,)] = query(built, "select count(distinct committee_id) from house_contributions where candidate_id = 'H6XX01001' and donor_kind = 'individual'")
    assert n == 2

def test_duplicate_source_id_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    append_duplicate_indiv_row(raw)
    result = run_dbt(raw, tmp_path, "build")
    assert result.returncode != 0
    assert "unique_house_contributions_source_id" in result.stdout
```

In `_published.yml`: `unique` and `not_null` on `house_contributions.source_id` (publish-blocking check 2).

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the models.
- [ ] **Step 4:** Run. Expected: PASS. If `source_id` collides across `indiv` and `pas2` on real data, Task 11 shows it; don't widen the key without Craig.
- [ ] **Step 5: Commit.** `git commit -m "Build the House contributions table with source IDs"`.

### Task 11: Measure the total gap on real data (decision gate)

**Files:**
- Create: `pipeline/dbt/models/audit/member_total_gap.sql` (materialized as a table, never published)

Per committee in `house_committees`: `itemized_from_rows_cents` (non-memo individual rows), `itemized_from_summary_cents`, `gap_cents`, `coverage_end_date`, and the candidate.

- [ ] **Step 1:** On the build machine, fetch the summary: `python3 -m fec.fetch_raw 2026 committee_summary --raw-dir data/fec`, then `RECEIPTS_RAW_DIR=data/fec dbt build --select +member_total_gap --project-dir pipeline/dbt --profiles-dir pipeline/dbt`.
- [ ] **Step 2:** Report to Craig: committees checked, committees with `gap_cents != 0`, the five largest gaps with their FEC committee pages, and any `source_id` collisions from Task 10.
- [ ] **Step 3:** Craig decides: (a) the check is exact as written, (b) the comparison changes, or (c) listed exceptions, each with a reason, kept as a seed under `rules/`. The decision goes in ARCHITECTURE.md.
- [ ] **Step 4: Commit.** `git commit -m "Add the member total gap audit"`.

**Done when:** Craig has picked (a), (b) or (c). Task 12 waits on it.

### Task 12: Member totals and the blocking total check

**Files:**
- Create: `pipeline/dbt/models/published/house_candidate_totals.sql`
- Create: `pipeline/dbt/tests/assert_member_totals_match_fec.sql`
- Test: `pipeline/tests/test_dbt_totals.py`

**Interfaces:**
- Produces: `house_candidate_totals`: `candidate_id`, `individual_itemized_cents` (null when the candidate has no rows and no summary), `committee_contributions_cents`, `as_of` (latest `coverage_end_date`). External Parquet.
- The singular test returns one row per committee whose non-memo itemized sum differs from the summary figure, or that has rows but no summary row. Any row fails `dbt build` (publish-blocking check 1), adjusted to Task 11's decision.

- [ ] **Step 1: Failing tests**

```python
def test_refund_counts_and_memo_does_not(built):
    [(cents,)] = query(built, "select individual_itemized_cents from house_candidate_totals where candidate_id = 'H6XX01001'")
    assert cents == 250050 - 10000 + 30000

def test_no_money_is_null_not_zero(built):
    [(cents,)] = query(built, "select individual_itemized_cents from house_candidate_totals where candidate_id = 'H6XX02002'")
    assert cents is None

def test_total_mismatch_blocks_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    set_summary_itemized(raw, "C90000001", "9999.00")
    result = run_dbt(raw, tmp_path, "build")
    assert result.returncode != 0
    assert "assert_member_totals_match_fec" in result.stdout

def test_rows_without_a_summary_block_the_build(tmp_path):
    raw = copy_fixtures(tmp_path)
    drop_summary_row(raw, "C90000002")
    assert run_dbt(raw, tmp_path, "build").returncode != 0
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the model and the test.
- [ ] **Step 4:** Run. Expected: PASS, and `pytest -m dbt` still green on the clean fixtures.
- [ ] **Step 5: Commit.** `git commit -m "Block publish when a member's total differs from FEC's"`.

### Task 12a: Shared seeds for constants

Constants move out of Python into CSV seeds that Python and dbt both read. Behavior doesn't change, and the exporters' byte-identical rerun proves it.

**Files:**
- Create: `rules/seeds/named_committees.csv`

```csv
key,committee_id,name
aipac,C00797670,AIPAC PAC
udp,C00799031,UNITED DEMOCRACY PROJECT
```

- Create: `rules/seeds/corporate_pac_codes.csv`

```csv
field,code
committee_type,Q
committee_type,N
committee_type,V
committee_type,W
organization_type,C
organization_type,T
```

- Create: `pipeline/fec/seeds.py`
- Modify: `pipeline/fec/candidate_money.py` (`AIPAC`, `UDP` read from the seed), `pipeline/fec/committee.py` (`is_corporate_pac` reads its codes from the seed)
- Test: `pipeline/tests/test_seeds.py`

**Interfaces:**
- Produces:
  - `SEEDS_DIR = Path(__file__).parents[2] / "rules" / "seeds"`
  - `read_seed(name: str) -> list[dict[str, str]]`: rows of `{SEEDS_DIR}/{name}.csv` as dicts.
  - `named_committee(key: str) -> CommitteeId`: raises `KeyError` for an unknown key and `ValueError` if the key appears twice.
  - `corporate_pac_codes() -> tuple[frozenset[CommitteeType], frozenset[OrganizationType]]`.
  - `AIPAC = named_committee("aipac")` and `UDP = named_committee("udp")` keep their names in `candidate_money.py`, so no caller changes.

- [ ] **Step 1: Failing tests**

```python
def test_named_committees_come_from_the_seed():
    assert named_committee("aipac") == CommitteeId("C00797670")
    assert named_committee("udp") == CommitteeId("C00799031")

def test_unknown_key_fails_loudly():
    with pytest.raises(KeyError):
        named_committee("nope")

def test_corporate_pac_codes_match_the_old_rule():
    committee_types, organization_types = corporate_pac_codes()
    assert committee_types == {CommitteeType.PAC_QUALIFIED, CommitteeType.PAC_NONQUALIFIED, CommitteeType.HYBRID_PAC_QUALIFIED, CommitteeType.HYBRID_PAC_NONQUALIFIED}
    assert organization_types == {OrganizationType.CORPORATION, OrganizationType.CORPORATION_WITHOUT_CAPITAL_STOCK}
```

- [ ] **Step 2:** `pytest pipeline/tests/test_seeds.py -v`. Expected: FAIL, module not found.
- [ ] **Step 3:** Write `fec/seeds.py`; point `candidate_money.py` and `Committee.is_corporate_pac` at it, and delete the literals they replace.
- [ ] **Step 4:** `pytest -m "not local_pin" -q`, then the exporter loop from Task 2 Step 6 and `git diff --exit-code docs/`. Expected: all pass, no diff.
- [ ] **Step 5:** `grep -rn "C00797670\|C00799031" pipeline/fec pipeline/exporters pipeline/results`. Expected: no hits outside tests.
- [ ] **Step 6: Commit.** `git commit -m "Define tracked committees and corporate PAC codes once, as seeds"`.

### Task 13: Bloc rules package

**Files:**
- Create: `rules/dbt_project.yml` (project `receipts_rules`), `rules/README.md` (how a rule is written and disputed, three short paragraphs)
- Create: `rules/models/blocs/aipac.sql`, `rules/models/blocs/corporate_pac.sql`, `rules/models/blocs/_blocs.yml`
- Create: `rules/seeds/bloc_overlaps_allowed.csv` (header only: `bloc_a,bloc_b,reason,approved_by,approved_on`); the package's seed folder already holds Task 12a's seeds
- Create: `pipeline/dbt/packages.yml` (`- local: ../../rules`), `pipeline/dbt/models/published/donor_blocs.sql`, `house_candidate_bloc_money.sql`
- Test: `pipeline/tests/test_dbt_blocs.py`

**Interfaces:**
- Every bloc rule is one SQL model tagged `bloc_rule` that returns `donor_committee_id`, `bloc`, `rule` (plain words shown on screen, such as `listed as AIPAC in named_committees` or `PAC sponsored by a corporation`).
- `aipac`: committees in `named_committees` with `key = 'aipac'`.
- `corporate_pac`: `stg_fec__committees` whose `committee_type` and `organization_type` both appear in `corporate_pac_codes`, the same seed `Committee.is_corporate_pac` reads.
- `donor_blocs` unions every model tagged `bloc_rule` by looping over `graph.nodes`, so a new rule needs no edit here. External Parquet.
- `house_candidate_bloc_money`: `candidate_id`, `bloc`, `rule`, `amount_cents`, `contribution_count`, from non-memo committee rows in `house_contributions`. External Parquet.

- [ ] **Step 1: Failing tests**

```python
def test_each_bloc_match_carries_its_rule(built):
    rows = set(query(built, "select donor_committee_id, bloc, rule from donor_blocs"))
    assert ("C00797670", "aipac", "listed as AIPAC in named_committees") in rows
    assert ("C90000101", "corporate_pac", "PAC sponsored by a corporation") in rows

def test_corporate_pac_rule_matches_the_python_rule(built):
    sql = {r[0] for r in query(built, "select donor_committee_id from donor_blocs where bloc = 'corporate_pac'")}
    python = {c.committee_id for c in read_committees(FIXTURES / "2026/cm/cm.txt") if c.is_corporate_pac}
    assert sql == python

def test_bloc_money_per_candidate(built):
    rows = set(query(built, "select candidate_id, bloc, amount_cents from house_candidate_bloc_money"))
    assert rows == {("H6XX01001", "aipac", 500000), ("H6XX01001", "corporate_pac", 100000), ("H6XX03003", "corporate_pac", 200000)}
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the package and the two published models.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Publish bloc rules as a dbt package in rules/"`.

### Task 14: The bloc overlap check

**Files:**
- Create: `pipeline/dbt/tests/assert_no_unruled_bloc_overlap.sql`
- Test: `pipeline/tests/test_dbt_blocs.py` (extend)

The test returns every donor in two or more blocs whose bloc pair (sorted) isn't in `bloc_overlaps_allowed` (publish-blocking check 3).

- [ ] **Step 1: Failing tests**

```python
def test_unruled_overlap_blocks_the_build(tmp_path):
    raw, rules = copy_fixtures_and_rules(tmp_path)
    add_named_committee(rules, "aipac", "C90000101")
    result = run_dbt(raw, tmp_path, "build", rules_dir=rules)
    assert result.returncode != 0
    assert "assert_no_unruled_bloc_overlap" in result.stdout

def test_a_listed_overlap_passes(tmp_path):
    raw, rules = copy_fixtures_and_rules(tmp_path)
    add_named_committee(rules, "aipac", "C90000101")
    allow_overlap(rules, "aipac", "corporate_pac", reason="fixture")
    assert run_dbt(raw, tmp_path, "build", rules_dir=rules).returncode == 0
```

`run_dbt` gains `rules_dir: Path | None = None`; when set, it copies `pipeline/dbt` into `tmp_path` and points `packages.yml` at `rules_dir`.

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the test SQL and the runner option.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Block publish when a donor sits in two blocs without a rule"`.

### Task 15: Nightly workflow and CI

**Files:**
- Create: `.github/workflows/pipeline-nightly.yml`
- Modify: `.github/workflows/checks.yml` (install `'.[dev,pipeline]'`, so `pytest -m "not local_pin"` includes the dbt tests)
- Modify: `README.md` (Status: the nightly pipeline, what it checks, that nothing publishes yet), `ARCHITECTURE.md` (what's built)

```yaml
name: Pipeline (nightly)
on:
  schedule:
    - cron: "0 7 * * *"
  workflow_dispatch:
concurrency: pipeline
jobs:
  build:
    runs-on: ubuntu-latest
    env:
      RECEIPTS_RAW_DIR: pipeline/.raw
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -e '.[pipeline]'
      - name: Fetch
        run: python3 -m fec.fetch_raw 2026 cn cm ccl webl committee_summary pas2 indiv
      - name: Build and check
        run: |
          dbt deps --project-dir pipeline/dbt --profiles-dir pipeline/dbt
          dbt build --project-dir pipeline/dbt --profiles-dir pipeline/dbt
      - name: Disk and time used
        if: always()
        run: df -h . && du -sh pipeline/.raw pipeline/.build || true
      # Stand-in for publishing until step 3 sends this to R2 and loads D1.
      - name: Publish
        uses: actions/upload-artifact@v4
        with:
          name: published-${{ github.run_id }}
          path: |
            pipeline/.build/published/
            pipeline/.raw/manifest.json
          retention-days: 7
```

A failed `dbt build` fails the job, and GitHub skips the later steps, so Publish never runs on a failed check. The fixture tests in Tasks 10, 12 and 14 prove each check fails the build.

- [ ] **Step 1:** Write both workflow changes.
- [ ] **Step 2:** Push the branch; the `checks` workflow runs the dbt fixture tests. Expected: green.
- [ ] **Step 3: Commit.** `git commit -m "Run the House money pipeline nightly"`.

**Done when:** after merge, Craig runs "Pipeline (nightly)" by hand. Either it ends green with a `published-…` artifact holding five Parquet files and the manifest, or it fails on a check and has no artifact. The disk step's output answers open choice 8.

---

## After this plan

Step 3 swaps the Publish step for dated snapshots in R2 and a D1 load, and points the prototype at real files. The exporters and `docs/` retire there, along with the byte-identical check, once the screen files replace them.
