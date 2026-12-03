# The Receipts v2

Every person in Congress, and the money behind them, from FEC filings.
A voter guide for 2028, built one layer at a time.

**[VISION.md](VISION.md) is the one document that explains this
project**: what it is, why it is being rebuilt, the principles, and
how it gets built. Read it first.

## Status

The site is live at https://craigsochocki.github.io/receipts-v2/ —
the front page shows the intro and two tables (committees by
type, candidates by office); the data sources and the refresh
button live on their own page, docs/data.html. The pages fill
their tables from JSON files in docs/ exported from the
pinned data.

The 2026 committee master is pinned under data/fec/2026/cm/,
and the 2026 candidate master under data/fec/2026/cn/. A
GitHub Actions workflow refreshes the committee master daily;
a refresh can also be run by hand (python3 -m fec.refresh cm
2026) or from the button on the site. The fec package reads the
committee pin into Committee objects: every committee has a
validated ID, a name, and a type with a plain-English
description.

Next: the linkage file
that connects candidates to their committees, then one money
class at a time.
v1 (github.com/craigSochocki/the-receipts) stays live as the
reference while v2 is built.

## Rules for working here

See [AGENTS.md](AGENTS.md). The short version: one change per commit,
small pull requests, FEC filings are the source of truth, and no
difference from v1 is ever tuned away.
