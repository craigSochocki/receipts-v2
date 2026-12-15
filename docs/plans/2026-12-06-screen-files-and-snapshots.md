# Screen Files and Snapshots Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the nightly pipeline's checked Parquet into one prebuilt file per screen, publish each night as a dated, immutable, deduplicated snapshot in R2 with the raw files and the Parquet archive beside it, serve it read-only to the site, and prove it on one real screen (build step 3).

**Architecture:** dbt gains a `screens/` layer: one model per screen kind, each producing rows of `(path, body)` where `body` is the screen's JSON. A new `publish` package (I/O only) validates every body against its dataclass, writes it in canonical form, names it by its SHA-256, uploads only what the last snapshot lacked, and writes a create-once snapshot root that maps each path to its blob. A Pages Function reads that bucket, never writes it, and serves `/data/<snapshot>/<path>` with long cache headers; the site pins a snapshot in share links and shows "figures changed since" only when a figure on that screen moved. D1 and the Worker stay in step 4; step 3 leaves them a per-snapshot Parquet archive to load from.

**Tech Stack:** Python 3.12, dbt-core with dbt-duckdb, DuckDB, boto3 (R2's S3 API), Pydantic `TypeAdapter` (publish-time validation only), Cloudflare R2, Cloudflare Pages Functions (TypeScript), Astro with React islands, Vitest.

**Spec:** [ARCHITECTURE.md](../../ARCHITECTURE.md) (Serving, Versioning, Checks), with [SPEC.md](../../SPEC.md), [AGENTS.md](../../AGENTS.md) and the [step 1-2 plan](2026-12-06-reshape-and-pipeline-skeleton.md).

## Open choices

Each has a default, marked "lean", that the tasks are written to. Change a default before its task starts; the task names it. Craig settled all 14 on Dec 6; each is marked **Decided**.

1. **Decided Dec 6: how the site reaches R2.** Craig chose the lean: a Pages Function at `site/functions/data/[[path]].ts` with an R2 binding, so the data lives on the same origin as the site and needs no domain. It counts against the free plan's 100,000 Function requests a day; static pages don't. Alternative: an R2 custom domain on a Cloudflare zone, which costs no Function requests but needs a domain Craig owns and moves path resolution into the browser. Tasks 11, 12.
2. **Decided Dec 6: where the binding is set.** Done by Craig, as leaned: in the Pages dashboard (Settings, Bindings), so no `wrangler.toml` appears. Alternative: a `site/wrangler.toml` with `pages_build_output_dir`, which then becomes the source of truth for every Pages setting, including ones Craig has set by hand. Task 11, Craig setup.
3. **Decided Dec 6: how a snapshot is stored.** Craig chose the lean: content-addressed. Each screen file is stored once at `blobs/<sha256>.json`; a snapshot is a small root file that points at index shards (one per state for members and ledgers, one per two-digit committee suffix for donors, one for the story), and each shard maps paths to hashes. An unchanged file costs nothing new. Alternative: copy every file under `snapshots/<id>/`, which is simpler but grows by the whole site every night. Tasks 7, 8.
4. **Decided Dec 6: snapshot ID.** Craig chose the lean, with no fingerprint in the ID: the UTC date of the run, `YYYY-MM-DD`; a second publish the same day becomes `YYYY-MM-DD.2`. Share links read `?snapshot=2026-12-07`. Task 7.
5. **Decided Dec 6 (Craig: "Let's start with 7 days"): raw files stay 7 days.** The zips FEC served are stored once by checksum under `raw/` and uploaded even when a check fails, so a failing input can be inspected for a week. An R2 lifecycle rule (Craig setup item 8) deletes anything under `raw/` 7 days after upload; the pipeline itself never deletes. Snapshots and the archived Parquet are the long-term history. The nightly fetch manifest is small and kept forever at `manifests/<snapshot_id>.json`. A zip FEC hasn't changed is uploaded again the night after its copy expires. Task 9.
6. **Decided Dec 6: what "FILED THRU" shows.** Both dates, always: the latest contribution date counted in the member's figures (`rows_thru`) and the FEC summary's coverage end date (`as_of`), whatever the mark. The story's footer shows the latest of each across members. Tasks 2, 13.
7. **Decided Dec 6 (Craig: "Own step after"): seats in the funding story.** For step 3 the story file counts incumbents, `CAND_ICI = 'I'` in FEC's candidate file, by party, labeled as candidates running for re-election (`seats_basis: "incumbents_running"`). No story page ships in step 3, so this is an interim the next step replaces. The fuller scope (seats per Congress, "clean" candidates, independent expenditures, unofficial results) is its own step after this one; see "After this plan". Task 6.
8. **Decided Dec 6 (Craig: "One hidden proof page"): which screen ships in step 3.** One proof screen, the member money record with its evidence ledger, at `/receipts/member?id=<candidate_id>`, unlinked and `noindex` until Craig says it can be found. Story, donor and remaining screens get files now and pages later. Task 13.
9. **Decided Dec 6 (Craig: "Pydantic check"): validation library.** Pydantic `TypeAdapter` over the screen dataclasses, in the publish step only; this is the "generate or check steps only" use step 1-2 allowed. Alternative: a hand-rolled checker over `dataclasses.fields`. Task 7.
10. **Decided Dec 6 (Craig: "Lock after a month"): bucket lock.** None yet. After a month of clean nightly runs, Craig adds an R2 bucket lock with indefinite retention on `blobs/`, `snapshots/`, `manifests/` and `archive/` (not `raw/`, which expires after 7 days), so nothing there can be overwritten or deleted. Until then create-once writes (`If-None-Match: *`) protect them. Craig setup.
11. **Decided Dec 6 (Craig: "Keep until replaced"): the exporters, `docs/` and the byte-identical check.** They stay. Each retires in the commit where a screen file replaces the page that reads it; none does in this plan. Global Constraints.
12. **Decided Dec 6 (Craig: "Show city only"): what a ledger row shows.** Source ID, image number, filing number, contributor name, city, employer, date, amount, memo flag, donor committee and bloc. The contributor's city is shown as filed; ZIP and state are left out. A committee donor's row has no city. Tasks 1, 5.
13. **Decided Dec 6 (Craig: "Text until I confirm"): the FEC filing link.** Rows link to the filed page only once Craig has opened one link built from a real image number and confirmed it lands on the filing. FEC's site is unreachable from these sessions, so the pattern is unverified; AGENTS.md forbids guessed URLs. Until then the row shows the image number as text. Task 13.
14. **Decided Dec 6 (Craig: "Leave it for step 4"): D1 in step 3.** No D1 code. Step 3 archives each snapshot's published Parquet under `archive/<snapshot_id>/` and lists it in the root; step 4 loads D1 from there. Task 9, "Prepares for step 4".

## Setup only Craig can do

Nothing here is created by this plan's code, and no task starts the publish (Task 10) until items 1 to 4 and 8 are done. Exact names matter: the code reads them. Craig finished items 1 to 5 on Dec 6 and confirmed the Pages root directory is `site`.

1. **Create the R2 bucket.** Cloudflare dashboard, R2, Create bucket. Name: `receipts-data`. Location: automatic. Leave public access off (no r2.dev URL; it is rate-limited and not for production).
2. **Create an R2 API token scoped to that bucket.** R2, Manage R2 API Tokens, Create API token. Permission: **Object Read & Write**. Specify bucket: **Apply to specific buckets only**, `receipts-data`. TTL: forever (or a date you'll remember to rotate). Copy the **Access Key ID** and **Secret Access Key**; Cloudflare shows the secret once. This token can read and write objects in that one bucket and nothing else in the account.
3. **Add GitHub secrets.** Repo Settings, Secrets and variables, Actions.
   - Secret `CLOUDFLARE_ACCOUNT_ID`: the account ID from the R2 overview page (the endpoint is `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`).
   - Secret `R2_ACCESS_KEY_ID`: from item 2.
   - Secret `R2_SECRET_ACCESS_KEY`: from item 2.
   - Variable (not secret) `R2_BUCKET`: `receipts-data`.
4. **Bind the bucket to the Pages project.** Workers & Pages, the `receipts-v2` project, Settings, Bindings, Add, R2 bucket. Variable name: `RECEIPTS_DATA`. Bucket: `receipts-data`. Add it for **Production** and **Preview**, then redeploy. (Skip if open choice 2 moves to `wrangler.toml`.)
5. **Confirm the Pages root directory.** Settings, Build: the plan assumes root directory `site`, so Functions live at `site/functions/`. If the root is the repo root, tell me and Task 11 moves the folder.
6. **Step 3 needs no Cloudflare API token.** The bucket-scoped S3 keys in item 2 are narrower than any API token.
7. **For step 4, optional now.** Create D1 database `receipts` (Workers & Pages, D1, Create). Create an API token (My Profile, API Tokens, Custom token) with only **Account, D1, Edit**, on this account only, and add it as secret `CLOUDFLARE_API_TOKEN`. Step 4's plan will say exactly when it's needed.
8. **Expire raw files after 7 days (choice 5).** R2, `receipts-data`, Settings, Object lifecycle rules, Add rule. Name: `raw-7-days`. Prefix: `raw/`. Action: delete objects 7 days after upload. Nothing else in the bucket gets a rule.
9. **After a month of clean runs (choice 10).** After a month of clean runs: `wrangler r2 bucket lock add receipts-data --name keep-forever --prefix blobs/ --retention-indefinite`, and the same for `snapshots/`, `manifests/` and `archive/`.

## Global Constraints

- Python `>=3.12`; every new dependency pinned with `==` at the release current when its task starts (boto3, pydantic), in the `pipeline` extras.
- Money is integer cents in every screen file. The site formats; no file holds a formatted dollar string.
- Every row that came from a filing keeps `source_id` (FEC `SUB_ID`) and `source_file` all the way into the screen file.
- Every screen file carries `schema` (kind and version, such as `"member/1"`) and `filed_thru`.
- Every screen file that shows a figure carries `figures`: a list of `{key, label, value}` for each figure or verdict on that screen. "Figures changed since" compares these and nothing else.
- Marks never block: a member's `summary_status` (`matches`, `behind`, `filings_disagree`, `summary_missing`) is copied into their screens. The blocking check (published gifts against the raw bulk file) stays as step 2 left it and gates the screen publish.
- A missing figure is `null`, never `0`, so the site shows dashes.
- Screen shapes are dataclasses in `pipeline/model/screens.py`; the site's TypeScript types are generated from them and never edited by hand.
- Python fetches and publishes; dbt does the transforms; the publish package only validates, serializes, hashes and uploads.
- Published objects are written create-once (`If-None-Match: *`) except `latest.json`. Nothing in the pipeline deletes from the bucket; only the `raw/` lifecycle rule expires objects.
- The serving Function reads only. It has no code path that calls `put` or `delete`.
- The exporters, `docs/` and their byte-identical check stay in force.
- One change per commit; docs move with the code (README status and ARCHITECTURE.md "what's built" change in the commit that changes what exists).
- Commands run from the repo root. CI keeps `pytest -m "not local_pin"`.
- Legible code, sparse comments; US spelling; no em-dashes.
- Nothing merges, and the proof page isn't linked or indexed, without Craig's go-ahead.

## Review Focus

1. **A candidate with no money yet.** Their member file exists, with `null` figures, no ledger pages and `filed_thru: null`; the page shows NO RECEIPTS YET and dashes, never `$0.00`. Pinned in Tasks 3 and 13.
2. **A refund or a memo row on a ledger page.** A negative amount appears as filed; a memo row appears, flagged, and isn't summed into a figure. Pinned in Task 5.
3. **A share link to a snapshot that doesn't exist, or a path that isn't a screen.** The Function answers 404 and never falls through to "latest"; a path with `..`, a query string trick or an unknown prefix answers 404. Pinned in Task 11.
4. **A second publish on the same day, or a rerun after a failed upload.** The second gets `.2`; a rerun whose blobs already exist skips them (412 is success for a blob) and still writes its root once. A snapshot whose upload died before its root was written doesn't exist to readers. Pinned in Task 8.
5. **A figure that moves by one cent, or a figure that disappears.** Both count as changed and are named in the note; a reordered ledger with the same totals doesn't. Pinned in Task 12.

---

# Step 3: Screen files and snapshots

## File structure after step 3

| Path | Responsibility |
| --- | --- |
| `pipeline/dbt/models/published/house_candidates.py` | dbt Python model: one row per 2026 House candidate with `display_name`, party, state, district, incumbency |
| `pipeline/dbt/models/screens/*.sql` | one model per screen kind; rows of `(path, body)`; external Parquet |
| `pipeline/model/screens.py` | screen shapes as frozen dataclasses; `SCREENS` maps model name to class |
| `pipeline/model/typescript.py` | writes `site/src/lib/screens.generated.ts` from `screens.py` |
| `pipeline/publish/canonical.py` | canonical JSON bytes and their SHA-256 |
| `pipeline/publish/snapshot.py` | builds a snapshot plan (blobs, shards, root) from screen rows and the previous root; pure |
| `pipeline/publish/store.py` | `ObjectStore` protocol, `LocalStore`, `R2Store` |
| `pipeline/publish/__main__.py` | `python3 -m publish screens|raw|archive` |
| `site/functions/data/[[path]].ts` | read-only serving from R2 |
| `site/src/lib/data.ts` | `loadScreen`, snapshot pinning, `figuresChangedSince` |
| `site/src/pages/receipts/member.astro` + island | the proof screen |

Bucket layout:

```
raw/<sha256>.zip                    FEC zips as downloaded, stored once, expire after 7 days
manifests/<snapshot_id>.json        fetch manifest for that night, create-once, kept
archive/<snapshot_id>/<table>.parquet
blobs/<sha256>.json                 screen files and index shards, stored once
snapshots/<snapshot_id>.json        root, create-once
latest.json                         {"snapshot": "<id>"}, overwritten each publish
```

### Task 1: Candidates table with display names

**Files:**
- Modify: `pipeline/dbt/models/staging/stg_fec__candidates.sql` (add `CAND_ICI as incumbency`)
- Modify: `pipeline/dbt/models/staging/stg_fec__individual_contributions.sql`, `stg_fec__committee_contributions.sql` (add `FILE_NUM as file_number`)
- Modify: `pipeline/dbt/models/published/house_contributions.sql` (carry `file_number`, and `city` for individual rows, null for committee rows)
- Create: `pipeline/dbt/models/published/house_candidates.py`
- Modify: `pipeline/model/published.py` (add `HouseCandidate`; add `file_number: str` and `city: str | None` to `HouseContribution`), then regenerate `_contracts.yml`
- Test: `pipeline/tests/test_dbt_house.py`

**Interfaces:**
- Produces: `house_candidates`: `candidate_id`, `filed_name`, `display_name`, `party` (FEC code), `state`, `district`, `is_incumbent`. One row per 2026 House candidate in `house_committees`.
- Produces: `house_contributions.file_number`.
- The Python model builds `fec.candidate.Candidate` per row and reads `display_name`, so the override list and casing rules stay in one place.

- [ ] **Step 1: Failing tests**

```python
def test_candidates_carry_display_name_and_incumbency(built):
    rows = dict((r[0], r[1:]) for r in query(built, "select candidate_id, display_name, is_incumbent from house_candidates"))
    assert rows["H6XX01001"][1] is True
    assert rows["H6XX02002"][1] is False and rows["H6XX03003"][1] is False
    assert rows["H6XX01001"][0] == expected_display_name("H6XX01001")  # from the fixture cn row via Candidate

def test_contributions_keep_their_filing_number(built):
    assert query(built, "select count(*) from house_contributions where file_number is null or file_number = ''") == [(0,)]
```

- [ ] **Step 2:** Run `pytest pipeline/tests/test_dbt_house.py -m dbt -q`. Expected: FAIL.
- [ ] **Step 3:** Add the columns and the model; run `python3 -m model.dbt_contracts > pipeline/dbt/models/published/_contracts.yml`. An unknown party or state code fails the build with the code named, not a silent blank.
- [ ] **Step 4:** Run. Expected: PASS; `test_dbt_contracts.py` green.
- [ ] **Step 5: Commit.** `git commit -m "Publish House candidates with display names and incumbency"`.

### Task 2: The date each member's figures are filed through

**Files:**
- Modify: `pipeline/dbt/models/published/house_candidate_totals.sql` (add `rows_thru`), `pipeline/model/published.py`, `_contracts.yml`
- Test: `pipeline/tests/test_dbt_totals.py`

**Interfaces:**
- Produces: `house_candidate_totals.rows_thru` (date, null when the member has no counted rows): the latest `contribution_date` among non-memo rows counted in `individual_itemized_cents` or `committee_contributions_cents`. `as_of` keeps its meaning (summary coverage end).

- [ ] **Step 1: Failing tests**

```python
def test_rows_thru_is_latest_counted_gift(built):
    [(d,)] = query(built, "select rows_thru from house_candidate_totals where candidate_id = 'H6XX01001'")
    assert d == latest_non_memo_date("H6XX01001")

def test_memo_rows_do_not_move_rows_thru(tmp_path):
    raw = copy_fixtures(tmp_path)
    add_indiv_row(raw, "C90000001", date="12312026", memo=True)
    built = build(raw, tmp_path)
    [(d,)] = query(built, "select rows_thru from house_candidate_totals where candidate_id = 'H6XX01001'")
    assert d.isoformat() != "2026-12-31"

def test_no_rows_means_no_rows_thru(built):
    [(d,)] = query(built, "select rows_thru from house_candidate_totals where candidate_id = 'H6XX02002'")
    assert d is None
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Add the column; regenerate contracts.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Record the latest gift date behind each member's figures"`.

### Task 3: Screen shapes and generated TypeScript types

**Files:**
- Create: `pipeline/model/screens.py`, `pipeline/model/typescript.py`
- Create: `site/src/lib/screens.generated.ts` (generated)
- Test: `pipeline/tests/test_screens.py`

**Interfaces:**
- Produces, all `@dataclass(frozen=True)`, money in `int` cents, dates as `date`, lists as `tuple`:
  - `Figure(key: str, label: str, value: int | None)`
  - `LedgerRow(source_id, source_file, image_number, file_number, contributor_name, city: str | None, employer: str | None, contribution_date: date | None, amount_cents: int, is_memo: bool, donor_committee_id: str | None, bloc: str | None)`
  - `LedgerPageRef(path: str, committee_id: str, file_number: str, page: int, rows: int)`
  - `BlocLine(bloc, rule, amount_cents: int, contribution_count: int)`
  - `MemberScreen(schema: Literal["member/1"], candidate_id, display_name, party, state, district, is_incumbent: bool, filed_thru: date | None, summary_status: str, summary_as_of: date | None, figures: tuple[Figure, ...], blocs: tuple[BlocLine, ...], ledger_pages: tuple[LedgerPageRef, ...])`
  - `LedgerPage(schema: Literal["ledger/1"], candidate_id, committee_id, file_number, page: int, filed_thru: date | None, rows: tuple[LedgerRow, ...])`
  - `DonorRecipient(candidate_id, display_name, amount_cents: int, contribution_count: int)`
  - `DonorScreen(schema: Literal["donor/1"], committee_id, name, bloc: str | None, rule: str | None, filed_thru: date | None, figures: tuple[Figure, ...], recipients: tuple[DonorRecipient, ...])`
  - `PartyLine(party, seats: int, amount_cents: int | None)`
  - `StoryScreen(schema: Literal["story/1"], filed_thru: date | None, seats_basis: Literal["incumbents_running"], figures: tuple[Figure, ...], parties: tuple[PartyLine, ...], individual_cents: int | None, committee_cents: int | None, blocs: tuple[BlocLine, ...])`
  - `SCREENS: dict[str, type]` mapping `member_screens`, `ledger_pages`, `donor_screens`, `story_screen` to their class.
- Produces: `typescript.render(classes) -> str`; `python3 -m model.typescript > site/src/lib/screens.generated.ts`. `date` becomes `string` (ISO), `int` becomes `number`, `X | None` becomes `X | null`, `Literal` becomes a string literal type, `tuple[X, ...]` becomes `X[]`.

- [ ] **Step 1: Failing tests**

```python
def test_generated_typescript_is_committed():
    assert Path("site/src/lib/screens.generated.ts").read_text() == typescript.render(SCREENS.values())

def test_money_fields_are_int_cents():
    for cls in all_screen_classes():
        for f in dataclasses.fields(cls):
            if f.name.endswith("_cents"):
                assert strip_optional(f.type) is int

def test_every_screen_with_figures_has_filed_thru_and_schema():
    for cls in SCREENS.values():
        names = {f.name for f in dataclasses.fields(cls)}
        assert {"schema", "filed_thru"} <= names
```

- [ ] **Step 2:** Run `pytest pipeline/tests/test_screens.py -q`. Expected: FAIL.
- [ ] **Step 3:** Write the dataclasses and the generator; generate the TypeScript file. Add a `checks.yml` step that reruns the generator and fails on a diff (beside the contracts check).
- [ ] **Step 4:** Run. Expected: PASS; `cd site && npm run check` green.
- [ ] **Step 5: Commit.** `git commit -m "Define screen files as dataclasses and generate their TypeScript types"`.

### Task 4: Member screen files

**Files:**
- Create: `pipeline/dbt/models/screens/member_screens.sql`, `pipeline/dbt/models/screens/_screens.yml`
- Modify: `pipeline/dbt/dbt_project.yml` (`screens` materialized as external Parquet in `RECEIPTS_OUT_DIR/screens/`)
- Test: `pipeline/tests/test_dbt_screens.py`

**Interfaces:**
- Consumes: `house_candidates`, `house_candidate_totals`, `house_candidate_bloc_money`.
- Produces: `member_screens(path varchar, body varchar)`, path `members/<candidate_id>.json`, one row per candidate. `ledger_pages` is `[]` here; Task 5 fills it. `body` is JSON matching `MemberScreen`, built with DuckDB's `json_object`/`to_json`. `figures` keys: `individual_itemized_cents`, `committee_contributions_cents`, then `bloc:<bloc>` per bloc line. `filed_thru` is `rows_thru`.

- [ ] **Step 1: Failing tests**

```python
def test_every_candidate_has_a_member_file(built):
    assert screen_paths(built, "member_screens") == {f"members/{c}.json" for c in candidate_ids(built)}

def test_member_file_matches_its_dataclass(built):
    for body in screen_bodies(built, "member_screens"):
        TypeAdapter(MemberScreen).validate_json(body)

def test_no_money_member_has_null_figures_and_no_pages(built):
    m = screen(built, "members/H6XX02002.json")
    assert {f["key"]: f["value"] for f in m["figures"]}["individual_itemized_cents"] is None
    assert m["ledger_pages"] == [] and m["filed_thru"] is None

def test_member_carries_its_mark(built):
    assert screen(built, "members/H6XX01001.json")["summary_status"] in {"matches", "behind", "filings_disagree", "summary_missing"}
```

- [ ] **Step 2:** Run `pytest pipeline/tests/test_dbt_screens.py -m dbt -q`. Expected: FAIL.
- [ ] **Step 3:** Write the model.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Build a member screen file per House candidate"`.

### Task 5: Evidence ledger pages

**Files:**
- Create: `pipeline/dbt/models/screens/ledger_pages.sql`, `pipeline/dbt/macros/ledger_page_number.sql`
- Modify: `pipeline/dbt/models/screens/member_screens.sql` (list each page in `ledger_pages`)
- Test: `pipeline/tests/test_dbt_screens.py`

**Interfaces:**
- Produces: `ledger_pages(path, body)`, path `ledger/<candidate_id>/<committee_id>-<file_number>-<page>.json`, `page` from 1. Rows are ordered by `source_id` within one filing and cut every 1,000. A filing never changes once filed (an amendment is a new filing number), so an old page's bytes stay the same and dedupe to one blob.
- Rows carry exactly `LedgerRow`'s fields: city, but no ZIP or state (choice 12). `bloc` comes from `donor_blocs` for committee donors.

- [ ] **Step 1: Failing tests**

```python
def test_ledger_rows_keep_source_ids_and_city_but_not_zip(built):
    for body in screen_bodies(built, "ledger_pages"):
        for row in json.loads(body)["rows"]:
            assert row["source_id"] and "city" in row and "zip_code" not in row and "state" not in row

def test_refund_and_memo_rows_appear_as_filed(built):
    rows = all_ledger_rows(built, "H6XX01001")
    assert any(r["amount_cents"] == -10000 for r in rows)
    assert any(r["is_memo"] for r in rows)

def test_pages_cut_at_one_thousand_rows(tmp_path):
    raw = copy_fixtures(tmp_path)
    add_indiv_rows(raw, "C90000001", count=1001, file_number="9000001")
    built = build(raw, tmp_path)
    assert ledger_row_counts(built, "H6XX01001", "C90000001", "9000001") == {1: 1000, 2: 1}

def test_a_new_filing_leaves_old_pages_byte_identical(tmp_path):
    before = ledger_bodies(build(copy_fixtures(tmp_path / "a"), tmp_path / "a"))
    raw = copy_fixtures(tmp_path / "b"); add_indiv_rows(raw, "C90000001", count=3, file_number="9000002")
    after = ledger_bodies(build(raw, tmp_path / "b"))
    assert all(after[p] == body for p, body in before.items())

def test_member_file_lists_every_ledger_page(built):
    listed = {ref["path"] for ref in screen(built, "members/H6XX01001.json")["ledger_pages"]}
    assert listed == {p for p in screen_paths(built, "ledger_pages") if p.startswith("ledger/H6XX01001/")}
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the macro (page number from `row_number()` over `(candidate_id, committee_id, file_number) order by source_id`) and the model.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Build evidence ledger pages, one filing at a time"`.

### Task 6: Donor and story screen files

**Files:**
- Create: `pipeline/dbt/models/screens/donor_screens.sql`, `pipeline/dbt/models/screens/story_screen.sql`
- Test: `pipeline/tests/test_dbt_screens.py`

**Interfaces:**
- Produces: `donor_screens(path, body)`, path `donors/<committee_id>.json`, one per committee that gave to a House candidate; recipients ordered by amount, then candidate ID.
- Produces: `story_screen(path, body)`, path `story.json`, one row. Covers the funding story's money steps: seats by party (incumbents, choice 7), total, total by party, individual versus committee money, named blocs. Clusters, dark money and votes wait for their data.

- [ ] **Step 1: Failing tests**

```python
def test_story_seats_count_incumbents_by_party(built):
    story = screen(built, "story.json")
    assert sum(p["seats"] for p in story["parties"]) == incumbent_count(built)
    assert story["seats_basis"] == "incumbents_running"

def test_story_totals_add_up(built):
    story = screen(built, "story.json")
    assert story["individual_cents"] + story["committee_cents"] == sum_member_figures(built)

def test_donor_file_lists_what_it_gave(built):
    d = screen(built, "donors/" + aipac_committee_id(built) + ".json")
    assert d["bloc"] == "aipac" and d["recipients"]
    TypeAdapter(DonorScreen).validate_python(d)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write both models.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Build donor screen files and the funding story file"`.

### Task 7: Canonical files and the snapshot plan

**Files:**
- Create: `pipeline/publish/__init__.py`, `pipeline/publish/canonical.py`, `pipeline/publish/snapshot.py`
- Modify: `pyproject.toml` (package `publish`; `pydantic==…` in `pipeline` extras)
- Test: `pipeline/tests/test_publish_snapshot.py`

**Interfaces:**
- Produces: `canonical(value: object) -> bytes`: UTF-8 JSON, sorted keys, no whitespace, no NaN. `digest(data: bytes) -> str` (hex SHA-256).
- Produces: `ScreenFile(path: str, body: bytes)`; `read_screens(out_dir: Path) -> list[ScreenFile]` reads every `screens/*.parquet`, validates each body with `TypeAdapter(SCREENS[model])`, and re-serializes it canonically. An invalid body raises with its path.
- Produces: `shard_key(path: str) -> str`: `members/H6TX07123.json` → `members-TX`, `ledger/H6TX07123/...` → `ledger-TX`, `donors/C00123456.json` → `donors-56`, `story.json` → `story`.
- Produces: `next_snapshot_id(today: date, existing: set[str]) -> str`.
- Produces: `SnapshotPlan(snapshot_id, blobs: dict[str, bytes], root: bytes)`; `plan(snapshot_id, files, filed_thru, archive: dict[str, str], previous_root: dict | None) -> SnapshotPlan`. `blobs` holds every screen file and shard whose hash the previous snapshot didn't reference. The root is `{"snapshot", "filed_thru", "shards": {key: hash}, "archive": {table: sha256}}`.

- [ ] **Step 1: Failing tests**

```python
def test_same_input_same_root():
    assert plan("2026-12-07", FILES, D, {}, None).root == plan("2026-12-07", FILES, D, {}, None).root

def test_canonical_ignores_key_order():
    assert canonical({"b": 1, "a": 2}) == canonical({"a": 2, "b": 1})

def test_unchanged_files_are_not_uploaded_again():
    first = plan("2026-12-07", FILES, D, {}, None)
    second = plan("2026-12-08", FILES, D, {}, json.loads(first.root))
    assert all(h not in second.blobs for h in hashes_of(FILES))

def test_one_changed_member_uploads_one_file_and_its_shard():
    first = plan("2026-12-07", FILES, D, {}, None)
    second = plan("2026-12-08", with_changed(FILES, "members/H6XX01001.json"), D, {}, json.loads(first.root))
    assert len(second.blobs) == 2

def test_invalid_body_is_refused_with_its_path(tmp_path):
    write_screen_parquet(tmp_path, "member_screens", [("members/X.json", '{"schema": "member/1"}')])
    with pytest.raises(ValueError, match="members/X.json"):
        read_screens(tmp_path)

def test_second_publish_same_day():
    assert next_snapshot_id(date(2026, 12, 7), {"2026-12-07"}) == "2026-12-07.2"
    assert next_snapshot_id(date(2026, 12, 7), {"2026-12-07", "2026-12-07.2"}) == "2026-12-07.3"

def test_shards_stay_small():
    assert max(len(b) for k, b in plan_shards(fifty_state_sample())) <= 100_000
```

- [ ] **Step 2:** Run `pytest pipeline/tests/test_publish_snapshot.py -q`. Expected: FAIL.
- [ ] **Step 3:** Write the modules. If a shard would pass 100 KB, split it by district (`members-TX-1`) and say so in the root's shard key.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Plan dated, deduplicated snapshots from screen files"`.

### Task 8: Stores and the create-once write order

**Files:**
- Create: `pipeline/publish/store.py`
- Modify: `pyproject.toml` (`boto3==…` in `pipeline` extras)
- Test: `pipeline/tests/test_publish_store.py`

**Interfaces:**
- Produces: `class ObjectStore(Protocol)`: `put_once(key: str, data: bytes, content_type: str) -> bool` (False when the key already exists), `put(key, data, content_type) -> None` (only for `latest.json`), `get(key) -> bytes | None`, `keys(prefix: str) -> set[str]`.
- Produces: `LocalStore(root: Path)` for tests and dry runs; `R2Store(account_id, access_key_id, secret_access_key, bucket)` using boto3 against `https://<account_id>.r2.cloudflarestorage.com`, `put_object(..., IfNoneMatch="*")`, treating HTTP 412 as "already exists".
- Produces: `publish_snapshot(store, plan: SnapshotPlan) -> None`: blobs first, then `snapshots/<id>.json` with `put_once`, then `latest.json`. If the root's `put_once` returns False, raise: two runs must never share an ID.

- [ ] **Step 1: Failing tests**

```python
def test_existing_blob_is_skipped_not_overwritten(tmp_path):
    store = LocalStore(tmp_path); store.put_once("blobs/a.json", b"1", JSON)
    assert store.put_once("blobs/a.json", b"2", JSON) is False and store.get("blobs/a.json") == b"1"

def test_root_is_written_after_every_blob(tmp_path):
    store = RecordingStore(LocalStore(tmp_path))
    publish_snapshot(store, sample_plan())
    assert store.order.index("snapshots/2026-12-07.json") > max(i for i, k in enumerate(store.order) if k.startswith("blobs/"))
    assert store.order[-1] == "latest.json"

def test_failure_mid_upload_leaves_no_snapshot(tmp_path):
    store = FailingAfter(LocalStore(tmp_path), puts=2)
    with pytest.raises(UploadFailed):
        publish_snapshot(store, sample_plan())
    assert store.get("snapshots/2026-12-07.json") is None and store.get("latest.json") is None

def test_rerun_after_failure_completes(tmp_path):
    store = LocalStore(tmp_path)
    with pytest.raises(UploadFailed):
        publish_snapshot(FailingAfter(store, puts=2), sample_plan())
    publish_snapshot(store, sample_plan())
    assert json.loads(store.get("latest.json"))["snapshot"] == "2026-12-07"

def test_reusing_a_snapshot_id_is_refused(tmp_path):
    store = LocalStore(tmp_path); publish_snapshot(store, sample_plan())
    with pytest.raises(SnapshotExists):
        publish_snapshot(store, sample_plan(changed=True))
```

A `local_pin`-style marker `r2` holds one test that runs `R2Store` against a real bucket when `R2_*` variables are set; CI skips it.

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the store and `publish_snapshot`.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Write snapshots create-once, root last"`.

### Task 9: Raw files and the Parquet archive

**Files:**
- Modify: `pipeline/fec/fetch_raw.py` (keep the downloaded zip beside the extracted file; record `zip_sha256` in the manifest)
- Create: `pipeline/publish/__main__.py` (`raw`, `archive`, `screens` subcommands)
- Test: `pipeline/tests/test_fetch_raw.py`, `pipeline/tests/test_publish_cli.py`

**Interfaces:**
- Produces: manifest entries gain `zip_path`, `zip_sha256`, `zip_bytes`; existing fields unchanged.
- Produces: `python3 -m publish raw --store r2|local:<dir>`: uploads each zip to `raw/<zip_sha256>.zip` (create-once, so an unchanged FEC file is stored once) and the manifest to `manifests/<snapshot_id>.json`. Exits 0 when every object is written or already present.
- Produces: `python3 -m publish archive`: uploads each published Parquet table (not screens) to `archive/<snapshot_id>/<table>.parquet`; prints `{table: sha256}` for the root.
- Produces: `python3 -m publish screens`: reads screens, plans against the previous root (from `latest.json`), publishes. The snapshot ID is chosen once per run by `raw` and passed to the others with `--snapshot`.

- [ ] **Step 1: Failing tests**

```python
def test_manifest_records_the_zip_as_downloaded(fake_fec, tmp_path):
    manifest = fetch(tmp_path, ["cn"], source=fake_fec)
    entry = manifest["files"][0]
    assert sha256_of(tmp_path / entry["zip_path"]) == entry["zip_sha256"]

def test_same_zip_two_nights_is_stored_once(tmp_path):
    store = LocalStore(tmp_path / "bucket")
    run_cli(["raw", "--snapshot", "2026-12-07"], store, raw_dir=RAW)
    run_cli(["raw", "--snapshot", "2026-12-08"], store, raw_dir=RAW)
    assert len(store.keys("raw/")) == count_zips(RAW) and len(store.keys("manifests/")) == 2

def test_archive_lists_every_published_table(tmp_path):
    out = run_cli(["archive", "--snapshot", "2026-12-07"], LocalStore(tmp_path), out_dir=BUILT)
    assert set(json.loads(out)) == set(PUBLISHED)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Write the changes.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Keep FEC zips and archive published tables per snapshot"`.

### Task 10: Nightly publish

**Files:**
- Modify: `.github/workflows/pipeline-nightly.yml`
- Modify: `README.md` (Status: what publishes nightly and where), `ARCHITECTURE.md` (what's built)

The job becomes: fetch, then **raw upload** (`if: always() && steps.fetch.outcome == 'success'`, so a failing check still keeps its input), then dbt build, then archive and screens (only on success, which GitHub's default already gives). The upload-artifact stand-in goes. Secrets enter as env on the publish steps only:

```yaml
env:
  R2_ACCOUNT_ID: ${{ secrets.CLOUDFLARE_ACCOUNT_ID }}
  R2_ACCESS_KEY_ID: ${{ secrets.R2_ACCESS_KEY_ID }}
  R2_SECRET_ACCESS_KEY: ${{ secrets.R2_SECRET_ACCESS_KEY }}
  R2_BUCKET: ${{ vars.R2_BUCKET }}
```

A first step fails fast with a plain message if any of the four is empty, so a missing secret never looks like a pipeline bug. `workflow_dispatch` gains an input `dry_run` (default false) that publishes to `local:pipeline/.build/bucket` and uploads that folder as an artifact, so Craig can see a snapshot before anything reaches R2.

- [ ] **Step 1:** Write the workflow changes and the README and ARCHITECTURE.md lines.
- [ ] **Step 2:** Push; `checks` stays green.
- [ ] **Step 3: Commit.** `git commit -m "Publish raw files, archive and screen snapshots to R2 nightly"`.

**Done when:** after Craig's setup items 1 to 3 and merge, Craig runs the workflow with `dry_run: true` and the artifact holds `snapshots/<today>.json`, `latest.json`, blobs and raw zips; then a normal run puts the same layout in `receipts-data`. A second run the same night writes only `.2`'s root, its changed blobs and a manifest.

### Task 11: Serve snapshots read-only

**Files:**
- Create: `site/functions/data/[[path]].ts`, `site/functions/data/resolve.ts`
- Test: `site/functions/data/resolve.test.ts`

**Interfaces:**
- Consumes: binding `RECEIPTS_DATA: R2Bucket` (Craig setup item 4).
- Produces: `GET /data/latest` → `latest.json`, `Cache-Control: public, max-age=300`.
- Produces: `GET /data/<snapshot_id>/<path>` → root, then shard, then blob; `Cache-Control: public, max-age=31536000, immutable`; `ETag` is the blob hash. Responses go through the Cache API so a warm path skips R2.
- Produces: `resolve(store: { get(key): Promise<string | null> }, snapshotId, path) -> Promise<string | null>` (the blob key), pure apart from `store`.
- Only `GET` and `HEAD`; anything else is 405. A snapshot ID must match `^\d{4}-\d{2}-\d{2}(\.\d+)?$`; a path must match one of `^members/[A-Z0-9]+\.json$`, `^donors/C[0-9]+\.json$`, `^ledger/[A-Z0-9]+/C[0-9]+-[0-9]+-[0-9]+\.json$`, `^story\.json$`. Anything else is 404.

- [ ] **Step 1: Failing tests (Vitest, fake store)**

```ts
test("resolves a path through root, shard and blob", async () => {
  expect(await resolve(fake(SNAPSHOT), "2026-12-07", "members/H6XX01001.json")).toBe(`blobs/${HASH}.json`);
});
test("unknown snapshot is 404, never latest", async () => {
  expect(await handle(get("/data/2026-01-01/story.json"), env(fake(SNAPSHOT)))).toHaveStatus(404);
});
test.each(["../latest.json", "members/../../x", "blobs/abc", "story.json?x=1"])("refuses %s", async (p) => {
  expect(await handle(get(`/data/2026-12-07/${p}`), env(fake(SNAPSHOT)))).toHaveStatus(404);
});
test("never writes", async () => {
  const store = fake(SNAPSHOT, { put: () => { throw new Error("write"); }, delete: () => { throw new Error("delete"); } });
  await handle(get("/data/2026-12-07/story.json"), env(store));
});
test("POST is 405", async () => {
  expect(await handle(new Request("https://x/data/latest", { method: "POST" }), env(fake(SNAPSHOT)))).toHaveStatus(405);
});
```

- [ ] **Step 2:** Run `cd site && npx vitest run functions`. Expected: FAIL.
- [ ] **Step 3:** Write `resolve.ts` and the handler.
- [ ] **Step 4:** Run. Expected: PASS; `npm run build` still green.
- [ ] **Step 5: Commit.** `git commit -m "Serve snapshot files read-only from R2"`.

### Task 12: Snapshot pinning and "figures changed since"

**Files:**
- Create: `site/src/lib/data.ts`
- Test: `site/src/lib/data.test.ts`

**Interfaces:**
- Consumes: types from `screens.generated.ts`.
- Produces: `pinnedSnapshot(url: URL): string | null` (from `?snapshot=`, validated like the Function).
- Produces: `loadScreen<T>(path: string, snapshot?: string): Promise<{ snapshot: string; screen: T }>`; with no snapshot it reads `/data/latest` first.
- Produces: `figuresChangedSince(pinned: Figure[], latest: Figure[]): Change[]` where `Change = { key; label; was: number | null; now: number | null }`. A key present in one list and not the other is a change. Order is the pinned list's, then new keys.
- Produces: `shareUrl(path: string, snapshot: string): string`.

- [ ] **Step 1: Failing tests**

```ts
test("one cent is a change and is named", () => {
  expect(figuresChangedSince([fig("a", 100)], [fig("a", 101)])).toEqual([{ key: "a", label: "A", was: 100, now: 101 }]);
});
test("same figures in another order are no change", () => {
  expect(figuresChangedSince([fig("a", 1), fig("b", 2)], [fig("b", 2), fig("a", 1)])).toEqual([]);
});
test("a figure that disappears is a change", () => {
  expect(figuresChangedSince([fig("a", 1)], [])).toEqual([{ key: "a", label: "A", was: 1, now: null }]);
});
test("null to a value is a change", () => {
  expect(figuresChangedSince([fig("a", null)], [fig("a", 5)])).toHaveLength(1);
});
test("a bad snapshot param is ignored", () => {
  expect(pinnedSnapshot(new URL("https://x/?snapshot=../latest"))).toBeNull();
});
```

- [ ] **Step 2:** Run `cd site && npx vitest run src/lib/data.test.ts`. Expected: FAIL.
- [ ] **Step 3:** Write `data.ts`.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Pin snapshots in share links and name figures that changed"`.

### Task 13: Proof screen: member money record and evidence ledger

**Files:**
- Create: `site/src/pages/receipts/member.astro`, `site/src/components/MemberReceipt.tsx`, `site/src/components/LedgerTable.tsx`, `site/src/lib/filing-link.ts`
- Test: `site/src/components/MemberReceipt.test.tsx`, `site/tests/member.spec.ts` (Playwright, fixture responses)
- Modify: `README.md` (Status: the proof page and that it's unlinked)

**Interfaces:**
- Consumes: `loadScreen`, `figuresChangedSince`, `shareUrl`, `MemberScreen`, `LedgerPage`.
- Produces: `/receipts/member?id=<candidate_id>[&snapshot=<id>]`, with `<meta name="robots" content="noindex">` and no link from any other page.
- The page shows the receipt in the locked look: name, party, district; individual and committee figures; bloc lines with their rule; the mark ("Behind FEC's summary" or "Filings disagree", with the summary date) when not `matches`; footer `FILED THRU <rows_thru>` with the FEC summary's coverage date beside it, always (choice 6); a Share button that copies `shareUrl` with the snapshot being shown. A pinned snapshot older than latest shows "Figures changed since <date>" listing each change, and nothing when the list is empty. Each ledger page loads on demand.
- `filingLink(imageNumber: string): string | null` returns `null` until open choice 13 is settled; the ledger then shows the image number as text.

- [ ] **Step 1: Failing tests**

{% raw %}
```tsx
test("no money shows the empty stamp and dashes", () => {
  render(<MemberReceipt screen={noMoneyMember} />);
  expect(screen.getByText("NO RECEIPTS YET")).toBeVisible();
  expect(screen.queryByText("$0.00")).toBeNull();
});
test("behind mark shows the summary date", () => {
  render(<MemberReceipt screen={{ ...member, summary_status: "behind", summary_as_of: "2026-11-30" }} />);
  expect(screen.getByText(/Behind FEC's summary/)).toBeVisible();
});
test("footer shows FILED THRU", () => {
  render(<MemberReceipt screen={member} />);
  expect(screen.getByText(/FILED THRU/)).toBeVisible();
});
test("pinned and changed names what moved", () => {
  render(<MemberReceipt screen={member} changes={[{ key: "individual_itemized_cents", label: "Individual gifts", was: 100, now: 250 }]} pinned="2026-12-07" />);
  expect(screen.getByText(/Figures changed since/)).toBeVisible();
  expect(screen.getByText(/Individual gifts/)).toBeVisible();
});
test("no filing link until the pattern is confirmed", () => {
  render(<LedgerTable page={ledger} />);
  expect(screen.queryByRole("link", { name: /filing/i })).toBeNull();
});
```
{% endraw %}

The Playwright test serves fixture JSON for `/data/*` and checks the page loads, the ledger expands, and the page carries `noindex`.

- [ ] **Step 2:** Run `cd site && npm test`. Expected: FAIL.
- [ ] **Step 3:** Build the page and components from the prototype's receipt styles.
- [ ] **Step 4:** Run `npm test && npm run build && npx playwright test`. Expected: PASS.
- [ ] **Step 5: Commit.** `git commit -m "Add the member receipt proof page on real snapshot files"`.

**Done when:** after the first real publish, Craig opens `receipts-v2.pages.dev/receipts/member?id=<a real member>` on his phone and sees real figures, a FILED THRU date and a ledger; a share link reopens the same snapshot.

---

## Prepares for step 4

- **D1 loads from the archive, not from screens.** Each snapshot root lists `archive/<snapshot_id>/<table>.parquet` with its checksum, so step 4 loads exactly the tables a snapshot's screens were built from.
- **Schema stays generated.** The published dataclasses already make dbt contracts; step 4 adds a third generator for D1's `CREATE TABLE`, the same way Task 3 adds TypeScript.
- **The Worker has a read-only model to copy.** Task 11's Function is the pattern for step 4's query Worker: one binding, `GET` only, no write path, tests with a store that throws on write.
- **Frozen ask-box answers fit the bucket.** Step 4's one write (an answer frozen on Share) gets its own prefix and its own token; nothing in step 3 grants it.
- **Secrets step 4 adds:** `CLOUDFLARE_API_TOKEN` (D1 Edit only) and the D1 binding, per Craig setup item 7.

## Open risks

- **DuckDB at 50 states.** Building JSON for every member, donor and ledger page adds memory on top of the 39-million-row contribution file. Task 10's first run records peak memory and time beside the disk numbers; the fallback is to build ledger pages state by state.
- **Raw storage.** FEC rebuilds the full individual contributions zip often, about 1.5 GB a copy. With 7-day expiry (choice 5) `raw/` should hold a week of copies, roughly 10 GB at worst, around R2's free tier. Snapshots and the archive grow slowly because unchanged files are stored once.
- **Function quota and CPU.** The free plan allows 100,000 Function requests a day and 10 ms of CPU each. Shards are capped at 100 KB so parsing stays inside the CPU limit, and the Cache API serves repeat paths. If traffic outgrows it: Workers Paid ($5 a month) or open choice 1's custom domain.
- **Filing links unverified** (choice 13). Rows show image numbers as text until Craig confirms one link.
- **"Behind" will be common.** The last real run marked 1,786 of about 3,217 committees behind FEC's summary, because the bulk file lags. The proof page shows the mark plainly; it may read as alarming until the bulk file catches up.
- **Merging publishes real figures.** After Task 10 merges and secrets exist, the next nightly run puts real FEC figures at `/data/...` on the public site. The proof page is unlinked, but the data is reachable.
- **Pages root directory unknown** (Craig setup item 5). Functions only load from `<root>/functions/`.
- **No Bioguide crosswalk.** Seats and "member" mean FEC candidates until it exists; the story labels its seat count.

## After this plan

The next step, before the live layer, is Craig's scope for the funding story (Dec 6, "Own step after"). It has its own plan, [Congress turnover](2026-12-07-congress-turnover.md), which picks Call the Map for winners (Craig, Dec 7). The scope as first written:

- **Seats per Congress.** Store seats for the outgoing 119th and the incoming 120th Congress, so the story can show the change. This needs a seat source keyed to Congress, which likely means the Bioguide crosswalk.
- **"Clean" candidates.** A clean candidate takes no corporate PAC money, AIPAC and UDP included. Losing clean also counts outside spending for them or against their opponent, so FEC's independent expenditure data has to be fetched, staged and matched to candidates.
- **Incoming winners before January 3.** These come from fast unofficial election results until a free dataset is available. No source is chosen. AP's results are paid, so they need Craig's yes before anything depends on them.

After that, step 4 adds the live layer: D1 loaded from each snapshot's archive, the read-only Worker for explore filters and the ask box, and frozen ask-box answers. The remaining screens (funding story, donors, verdict once votes exist) move onto snapshot files one at a time, and the exporters, `docs/` and the byte-identical check retire with the last page that reads them.
