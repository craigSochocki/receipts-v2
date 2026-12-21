# AGENTS.md: The Receipts v2

Read `VISION.md` first. It is the whole brief: what this is, the
principles, and how it gets built. These are the working rules.

Then read `HANDOFF.md`: where the work stands and what is next.
`CHANGE_MAP.md` maps each surface (screens, fetches, decisions,
explainers, exports) to its owner files, generated files, checks
and workflows — read it before changing anything that spans two
places.

- **One change per commit**, named for what it does. A pull request
  is small enough to review in minutes. If it grows, split it.
- **Status lives in one file.** `HANDOFF.md` says where the work
  stands. Only the last PR of a stack updates it; the PRs below it
  leave it alone, so a stack never conflicts on it. README and the
  other docs change only in the PR that changes what they describe.
- **The filings are the standard.** v1 is a reference, not an
  oracle. A difference from v1 is a question, answered by going
  back to the filings; sometimes v2 will be the correct one. Never
  adjust a figure or a check to make a difference go away.
- **FEC filings are the source of truth.** No invented figures, no
  guessed URLs. Money is integer cents.
- **Code explains itself.** Small functions, names that say what a
  thing is. Comments only for what the code cannot show: an FEC
  quirk, a decision and who made it.
- **Use the language best suited to the task.** This repo is not
  Python-only. Whatever the language, the least code that does the
  job correctly wins.
- **When a PR merges** (Craig's rules, Dec 14, 2026):
  - Site-only PRs merge when their checks pass.
  - Small visual fixes (links, copy, spacing, bug fixes) merge on
    green and are listed for Craig afterward.
  - New screens and toys need a preview link and Craig's OK first.
  - Pipeline and fetching PRs get the real-data nightly dry run,
    a report, and Craig merges them.
  - Nothing else goes public without Craig's go-ahead. If a step
    is blocked, say what blocked it and stop.
