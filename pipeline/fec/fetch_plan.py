"""Which sources a run fetches: every one at night, only what a PR's change touches in a dry run.

A dry run restores last night's downloads first, then fetches over them the sources whose code the PR
changed. The campaign site crawls take most of a full fetch (about 19 of 23 minutes on Dec 15, 2026),
so they are fetched only when their own code changes.

    python3 -m fec.fetch_plan              # every source, in fetch order
    python3 -m fec.fetch_plan --without-crawls     # the nightly's own fetch; the crawls run apart
    python3 -m fec.fetch_plan --crawl-run          # the crawl workflow's fetch
    git diff --name-only | python3 -m fec.fetch_plan --changed   # the sources those files touch
"""

import argparse
import sys

FEC = ["cn", "cm", "ccl", "webl", "committee_summary", "pas2", "oth", "indiv", "ie"]
ROSTER = ["callthemap", "legislators"]
VOTES = ["house_votes", "senate_votes"]
CRAWLS = ["campaign_websites", "campaign_pages", "campaign_captures"]

# Fetch order matters: the crawls read the roster, and the pages and captures read the websites.
ALL = [*FEC, *ROSTER, *VOTES, "house_schedule", *CRAWLS, "govinfo_bills", "govinfo_bill_texts", "lda_filings", "ces", "voteview"]

# The nightly restores the crawls from their own run (publish.crawls), which fetches them after the files
# they read: the candidate master and the roster.
WITHOUT_CRAWLS = [key for key in ALL if key not in CRAWLS]
CRAWL_RUN = ["cn", "legislators", *CRAWLS]

# Code every source goes through. A change here fetches everything but the crawls.
SHARED = [
    "pipeline/fec/",
    "pipeline/publish/reuse.py",
    ".github/workflows/pipeline-nightly.yml",
]

# Code that fetches one group of sources, matched by path or folder. Checked before SHARED,
# so pipeline/fec/files.py fetches only the FEC files.
OWN = {
    "pipeline/fec/files.py": FEC,
    "pipeline/fec/refresh.py": FEC,
    "pipeline/fec/kept_rows.py": FEC,
    "pipeline/results/files.py": ROSTER,
    "pipeline/votes/": VOTES,
    "pipeline/schedule/house.py": ["house_schedule"],
    "pipeline/statements/fec_websites.py": ["campaign_websites"],
    "pipeline/statements/live_pages.py": ["campaign_pages"],
    "pipeline/statements/page_text.py": ["campaign_pages"],
    "pipeline/statements/wayback.py": ["campaign_pages", "campaign_captures"],
    "rules/seeds/campaign_sites.csv": ["campaign_pages", "campaign_captures"],
    "pipeline/bills/govinfo.py": ["govinfo_bills"],
    "pipeline/bills/govinfo_texts.py": ["govinfo_bill_texts"],
    "pipeline/bills/billtext.py": ["govinfo_bill_texts"],
    "pipeline/bills/keys.py": ["govinfo_bills", "govinfo_bill_texts"],
    "pipeline/lobbying/": ["lda_filings"],
    "pipeline/polls/ces.py": ["ces"],
    "pipeline/ideology/": ["voteview"],
}


def sources_for(changed: list[str]) -> list[str]:
    """The sources to fetch for these changed files, in fetch order; none when no fetch code changed."""
    wanted: set[str] = set()
    for path in changed:
        wanted.update(touched_by(path))
    return [key for key in ALL if key in wanted]


def touched_by(path: str) -> list[str]:
    for prefix, keys in OWN.items():
        if matches(path, prefix):
            return keys
    if any(matches(path, prefix) for prefix in SHARED):
        return WITHOUT_CRAWLS
    return []


def matches(path: str, prefix: str) -> bool:
    return path.startswith(prefix) if prefix.endswith("/") else path == prefix


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the sources a run fetches.")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--changed", action="store_true", help="read changed file paths from stdin")
    which.add_argument(
        "--without-crawls", action="store_true", help="every source but the site crawls"
    )
    which.add_argument(
        "--crawl-run", action="store_true", help="the site crawls and the files they read"
    )
    args = parser.parse_args()
    if args.changed:
        keys = sources_for(sys.stdin.read().split())
    else:
        keys = WITHOUT_CRAWLS if args.without_crawls else CRAWL_RUN if args.crawl_run else ALL
    print(" ".join(keys))


if __name__ == "__main__":
    main()
