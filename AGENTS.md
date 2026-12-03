# AGENTS.md: The Receipts v2

Read `VISION.md` first. It is the whole brief: what this is, the
principles, and how it gets built. These are the working rules.

- **One change per commit**, named for what it does. A pull request
  is small enough to review in minutes. If it grows, split it.
- **Asset stamps.** The pages load style.css and site.js through a
  `?v=` stamp, because the host caches each file separately and a
  new page paired with a cached old script breaks. When a commit
  changes either file, bump the stamp in all three pages in the
  same commit.
- **Docs move with the code.** If a commit changes what exists or
  what the project can do, the same commit updates the docs that
  describe it, README status first. A commit that leaves the docs
  describing a world that no longer exists is unfinished.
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
- **Nothing merges and nothing goes public without Craig's
  go-ahead.** If a step is blocked, say what blocked it and stop.
