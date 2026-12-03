# The Receipts v2

Every person in Congress, and the money behind them, from FEC filings.
A voter guide for 2028, built one layer at a time.

**[VISION.md](VISION.md) is the one document that explains this
project**: what it is, why it is being rebuilt, the principles, and
how it gets built. Read it first.

## Status

The site is live at https://craigsochocki.github.io/receipts-v2/ —
the front page shows the intro and four tables (committees by
type, candidates by office, committees by designation,
committee money by kind); a candidates page shows spotlight
tables of the money around the candidates running in 2026 and
the full roster of those candidates, with AIPAC, United
Democracy Project, and corporate PAC money marked per
candidate; the data sources and the refresh button live on
their own page, docs/data.html. The pages fill their tables from JSON
files in docs/ exported from the pinned data.

The 2026 pins live under data/fec/2026/: the committee
master (cm), the candidate master (cn), the candidate-committee
linkage (ccl), and pas2, the committee money for and against
candidates. A GitHub Actions workflow refreshes cm, cn, and
ccl daily, and a second workflow refreshes pas2 weekly on
Mondays; a refresh can also be run by hand (python3 -m
fec.refresh cm 2026) or from the button on the site. The fec
package reads the three masters into Committee, Candidate, and
Linkage objects, each with validated IDs and plain-English
descriptions of their codes.

The tier presets (Strict, Balanced, Lenient) as a display choice
over the corporate PAC figures are parked: Balanced and Lenient
judge corporate money against each candidate's total receipts,
and no pin holds total receipts yet. Next: checks for the code
itself (ruff, mypy, and a pytest suite over the readers, the
domain rules, and the money rules).
v1 (github.com/craigSochocki/the-receipts) stays live as the
reference while v2 is built.

## Rules for working here

See [AGENTS.md](AGENTS.md). The short version: one change per commit,
small pull requests, FEC filings are the source of truth, and no
difference from v1 is ever tuned away.
