# AGENTS.md: The Receipts v2

Read `VISION.md` first. It is the whole brief: what this is, the
principles, and how it gets built. These are the working rules.

- **One change per commit**, named for what it does. A pull request
  is small enough to review in minutes. If it grows, split it.
- **v1 is the oracle.** While v2 is built, the same pinned FEC
  snapshot goes in and the same dataset must come out. A difference
  from v1 is a bug or a change Craig approved in writing. Never
  adjust a figure or a check to make a difference go away.
- **FEC filings are the source of truth.** No invented figures, no
  guessed URLs. Money is integer cents.
- **Code explains itself.** Small functions, names that say what a
  thing is. Comments only for what the code cannot show: an FEC
  quirk, a decision and who made it.
- **Use the language best suited to the task.** This repo is not
  Python-only. Whatever the language, the least code that does the
  job correctly wins.
- **Nothing merges and nothing goes public without Craig's
  go-ahead.** If a step is blocked, say what blocked it and stop.
