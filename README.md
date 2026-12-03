# The Receipts v2

Every person in Congress, and the money behind them, from FEC filings.
A voter guide for 2028, built one layer at a time.

**[VISION.md](VISION.md) is the one document that explains this
project**: what it is, why it is being rebuilt, the principles, and
how it gets built. Read it first.

## Status

The site is live at https://craigsochocki.github.io/receipts-v2/ —
today it shows the intro and the data-sources table, which the
page fills from docs/sources.json. The 2026 committee master is
pinned under data/fec/, and the fec package refreshes it
(python3 -m fec.refresh cm 2026). Next: the committee reader,
then the roster, then one money class at a time, each diffed
against v1 (github.com/craigSochocki/the-receipts), which stays
live as the reference while v2 is built.

## Rules for working here

See [AGENTS.md](AGENTS.md). The short version: one change per commit,
small pull requests, FEC filings are the source of truth, and no
difference from v1 is ever tuned away.
