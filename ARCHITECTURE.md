# The Receipts: Architecture

How the record gets from the filings to a visitor's phone. Craig
made every decision here on Dec 6, 2026. What the product does is
in [SPEC.md](SPEC.md); why the project exists and its principles
are in [VISION.md](VISION.md).

**This is the target, not the code today.** Today a Python
pipeline reads pinned FEC files and exports JSON to `docs/`, and
the Astro site builds from that JSON (see [README.md](README.md)).
The pieces below get built one layer at a time, in the order
VISION.md sets. The Python code now lives in `pipeline/` beside
`site/`. The House and Senate money pipeline runs nightly beside the
exporters: raw fetch with checksums, dbt staging, the bloc rules
in `rules/`, Parquet tables, and the three checks below. It also
builds every seat of the 119th and 120th Congresses and each
member's Clean and Career Clean marks (see README.md). It
publishes to R2: raw downloads, a Parquet archive, and a dated,
deduplicated snapshot of screen files per night, which a Pages
Function serves read-only at `/data`. `worker/` arrives with its first real file.

## Priorities

Trust first, scale second. When the two pull apart, the record
stays correct and the scaling waits.

## Three layers

1. **Trusted core.** The pipeline builds the record from the
   filings. Nothing else writes the record.
2. **Serving.** The published record sits on Cloudflare's CDN as
   prebuilt files.
3. **Live layer.** A Worker answers what can't be prebuilt. It
   reads the record and never writes it.

```mermaid
flowchart TD
  subgraph core["Trusted core"]
    SRC["FEC, lobbying and vote sources"] --> FETCH["Python fetch, nightly"]
    FETCH --> RAW[("R2: raw files with checksums")]
    RAW --> DBT["dbt on DuckDB: staging, rules, published"]
    DBT --> PQ[("Parquet archive: source of truth")]
    PQ --> CHECK{"Checks pass?"}
    CRON["Cloudflare cron, hourly on vote days"]
  end
  CHECK -- no --> STOP["Publish blocked"]
  CHECK -- yes --> FILES[("CDN: dated snapshot of screen files")]
  CHECK -- yes --> D1[("D1")]
  CRON -- "new roll calls" --> FILES
  subgraph live["Live layer, read only"]
    WORKER["Worker: explore filters and ask box"]
  end
  D1 --> WORKER
  FILES --> PHONE["Phone: Astro + React islands, verdict computed here"]
  WORKER --> PHONE
  WORKER -- "on Share only" --> SHARED[("Shared answer files")]
```

## Serving

- Each designed screen gets one prebuilt file on the CDN, about
  50 KB. A screen loads its own file and nothing more.
- D1 and a Worker serve only the explore filters and the ask box.
- The Parquet archive is the source of truth. Screen files and
  D1 are built from it and can be rebuilt from it at any time.

## Pipeline

Every night, in GitHub Actions:

1. Fetch the FEC, lobbying and vote sources. An FEC file whose
   date and size haven't changed since last night is restored
   from last night's copy in R2 instead.
2. Keep the raw files in R2, each with a checksum.
3. Clean and match.
4. Build the Parquet archive.
5. Check totals against the FEC. A failed check blocks the
   publish.
6. Publish the screen files and load D1.

On vote days a Cloudflare cron runs hourly and patches new
roll-call votes into the member and bill files.

### Tooling

- **Python** fetches, and does nothing else.
- **dbt on DuckDB** does the rest, in three stages: staging
  (cleans the raw files), rules (one public SQL file per bloc
  rule, with lists such as committees and employers kept as
  seeds), and published tables.

### Checks that block a publish

- Our published gifts match FEC's raw file. Committee by
  committee, the individual gifts we publish have the same row
  count and dollars as FEC's bulk file. Any gap is our own bug, a
  dropped row or a double count.
- Every source ID is unique and not null.
- No donor sits in two blocs unless a rule says so.

### Marks that never block

- FEC's raw file against FEC's summary. Committee by committee,
  the itemized gifts (types 15 and 15E, memo rows out) are
  compared with FEC's committee summary, and each member is
  marked: matches, behind (the bulk file runs behind the
  summary), filings disagree (the rows add up to more, such as a
  gift over the limit filed at full value), or summary missing.

## Data model

- **Raw mirror:** the source files, untouched.
- **Shared model:** office agnostic, so other offices fit later
  without a new schema.
- Every core row keeps its source ID, such as the FEC `SUB_ID`.
  The filing link on screen is built from it.

### Funder blocs

Donors are matched to blocs by published rules. Each match shows
the rule that made it, such as "matched by employer", and anyone
can dispute it.

## Verdict

- Computed on the phone. A visitor's ratings stay in browser
  storage and never leave the device.
- The formula is public code.
- Later: an opt-in share that feeds a visitor tally.

## Ask box

An AI writes a read-only query, and the visitor sees that query.
The answer is the records it returns, nothing written by the AI.
An AI prose answer with citations is an open question.

## Promises

Each promise is sorted by type:

- **Specific:** tied to a bill ID and a yes or no direction.
  Scored automatically from the vote. An AI proposes the link
  and quotes the promise; anything it is unsure of falls to
  judgment.
- **Vague:** shown, never scored.
- **Judgment:** Craig reviews these in a blind queue that hides
  name and party, for KEPT and VOID alike. Every call is
  published with its reasoning and can be disputed. A second
  reviewer joins once volunteers exist.

At launch only specific promises are live. Judgment promises
show PENDING until reviewed, most-visited members first.

## Versioning

- Each nightly publish is an immutable, dated snapshot. The site
  reads the latest; a share link pins its date.
- Snapshots are kept forever. A file that didn't change is
  stored once.
- A pinned receipt says "figures changed since" only when a
  figure or the verdict on that receipt would read differently
  today, and it names what moved. Amendments that change no
  figure still show in the evidence ledger.
- Ask box and filter answers are frozen on Share: the query, its
  rows and the date are saved as a small file. The link opens
  that file and reruns the query for the "changed since" note.
  That file is the only write the live layer makes, and it
  never touches the record.

## Forecasts

- Published rules: the party line, adjusted by the member's votes
  on similar bills and by their funding blocs. The "why" shown
  is the rule.
- Every forecast is logged before the vote, which builds the
  track record.
- A trained model may replace the rules only if the track record
  shows it beats them.

## Front end

Astro with React islands, as today.

## Repo layout

One repo, receipts-v2:

| Folder | Holds |
| --- | --- |
| `site/` | The Astro site |
| `pipeline/` | Fetch code and the dbt project |
| `rules/` | Bloc rules and seed lists, public |
| `worker/` | The Cloudflare Worker |

## Where this changes earlier docs

- **D1 replaces Neon Postgres.** MIGRATION.md and SPEC.md name
  Neon for the first server feature; this plan uses D1.
- **dbt comes back.** VISION.md counts v1's dbt project among the
  layers that piled up. Here dbt is the single transform step:
  with Python limited to fetching, the transforms the exporters
  do today move into it.
- **Pins.** VISION.md says pinned bulk files feed the dataset and
  the API only audits it. The nightly fetch keeps that rule if it
  pulls bulk files; each dated snapshot, with its checksums, is
  the pin.
- **Exported JSON.** Today the exporters write JSON to `docs/`,
  and CI checks that a rerun is byte-identical. The target
  publishes screen files to the CDN instead. How that check
  carries over is decided when the pipeline moves.

## Open questions

1. Should the ask box also give an AI prose answer with
   citations?
2. Does DuckDB hold up at all 50 states? It runs on one machine,
   and dbt allows swapping the engine if it doesn't.
