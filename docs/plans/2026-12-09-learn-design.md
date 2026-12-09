# Learn: design plan

Date: 2026-12-09. Status: decided in a design interview with Craig. Scope: the Learn feature at `/receipts/app/learn`, the jargon help used across the app, and finishing the Read the Floor track. Money is the next track; Elections follows.

Read this with SPEC.md and docs/decisions.md. Where they conflict, ask Craig.

## 1. Why Learn exists

The record only holds people to account if visitors can read it. Learn teaches a casual voter on a phone just enough to read votes, money and elections on this site. Money is the hook and the record is the product, so Learn always starts from a real record and ends by sending the visitor back to one.

## 2. Decisions

| # | Question | Decision |
|---|----------|----------|
| 1 | Course or inline help | Both, linked. Learn has a course of tracks, and jargon anywhere in the app opens short help that links into the matching level. |
| 2 | Shape of a level | Record first. A level opens on a real record, asks for one guess, explains, then sends the visitor to the record. |
| 3 | Level names | Two-digit number plus topic, e.g. `07 Kill votes`. Drop the school-age labels (Toddler, Kindergartner, etc.). |
| 4 | Progress | Quiet ticks saved in the browser (localStorage). No account, no score, no finish stamp. |
| 5 | House and Senate | Keep the fork at level 06: `06H 07H` and `06S 07S`, rejoining at `08`. |
| 6 | Jargon tap | Bottom sheet. |
| 7 | Which words are marked | Only a term's first use on each screen, with a dotted underline. |
| 8 | Where examples come from | A hand-picked teaching record inside the lesson, plus a fresh one at the end: the newest matching record from the nightly data. |
| 9 | Guess step | One guess, then reveal the answer and why. No retry, no score. |
| 10 | Next track | Close out Read the Floor first, then Money (it can open on FEC filings the pipeline already fetches), then Elections. |
| 11 | Senate path | Mirror the House path: 06S reads the Senate floor (unanimous consent, holds, who controls the floor); 07S shows the filibuster, where a cloture vote is often the real decision (60 vs 51). |
| 12 | Level name style | Short topics, not questions. Final Floor names in section 9. |
| 13 | Visuals | Visuals wherever possible, from one shared kit: chamber dots (reused from the money story) and a bill path strip. See section 10a. |
| 14 | Dots and the guess | Chamber dots stay grey until the guess, then fill in with the vote. The fill is the reveal. |

## 3. Information architecture

```
/receipts/app/learn                 Learn home: three tracks, glossary link
/receipts/app/learn/floor           Read the Floor: level list
/receipts/app/learn/floor/01 ... 05
/receipts/app/learn/floor/06h, 07h  House path
/receipts/app/learn/floor/06s, 07s  Senate path
/receipts/app/learn/floor/08
/receipts/app/learn/money           Next track (outline until written)
/receipts/app/learn/elections       After Money (outline until written)
/receipts/app/learn/glossary        All terms, A to Z; each entry anchor-linkable
```

Each level has its own URL so the jargon sheet can deep-link to it. Keep the current track pages working; a track page becomes the level list.

## 4. Learn home and track page

- Learn home keeps the current heading, intro and three track entries. Each track shows its question line and progress as `3 of 8` once the visitor has started; nothing before that.
- A track not yet written shows "Outline" and its level titles, not clickable bodies.
- Track page: a list of levels, one row each: `✓ 01 Why rules exist`. The next unread level is bold with an arrow. At 06 the list shows two short rows, House and Senate, each a mini path, then 08.
- Progress is quiet: ticks and the bold next level only. No percentages, badges, streaks or nudges.

## 5. Level page (record first)

Every level follows the same five parts, top to bottom:

1. **Header:** `07H Kill votes` and a one-line big idea.
2. **The record:** a receipt-style block (mono figures, as elsewhere in the app) showing the hand-picked record, e.g. roll call, date, question, with the result hidden until the guess. The level's visual (section 10a) sits right under it. It links to the record's own page or source.
3. **Guess:** one question about the record with 2 or 3 answers. On tap, lock the answer, mark the right one, and show the reveal. Wrong answers are not called out harshly; the reveal just says what happened.
4. **Explain:** short plain-English body text. Terms are marked per the jargon rules (section 6). Levels 01 to 03 may have no single record that fits; they may open on a simple record-like example from the site's own data or a hand-picked one, still in the receipt block.
5. **Now find one:** the newest record from the nightly data that matches this level's pattern (for 07H, the newest motion to recommit), with a link into Votes or the right screen. If none exists in current data, hide this block; never show a placeholder.

Bottom of page: `Next: 08 Workarounds →` and `← Back to track`. Reaching the bottom of a level (or answering its guess) marks it done.

Level 08 keeps its note that the record shows actions, not motives.

## 6. Jargon help across the app

- **Term list:** one glossary data file (e.g. `site/src/data/glossary.json` or the existing glossary source) is the single source. Each term: `id`, `term`, `aliases`, `plain` (one sentence), `level` (e.g. `floor/07h`, optional), `chamber` (optional).
- **Marking:** on every app screen (story, verdict, explore, votes, evidence, Learn), the first use of a term on that screen gets a dotted underline and is tappable. Later uses on the same screen stay plain. Match on term and aliases, case-insensitive, whole words.
- **Bottom sheet:** opens from the bottom, keeps the page in place, closes on swipe down, tap outside, or Escape. Contents: term in bold, the one-line plain meaning, `Go deeper: 07 Kill votes →` (if a level is set), and `Glossary →` (anchor to the term).
- **Chamber routing:** a term on a Senate record links to the Senate path level; on a House record, the House path.
- **Accessibility:** marked terms are buttons with an accessible name ("Explain motion to recommit"); the sheet traps focus and returns it to the term on close.

## 7. Progress storage

- localStorage key `receipts.learn.v1`: `{ "done": ["floor/01", "floor/07h"], "updated": "<ISO date>" }`.
- Nothing leaves the device. No analytics on answers.
- If storage is unavailable, everything works with no ticks.

## 8. Fresh examples (data)

- Each level that has a fresh ending declares a matcher: which screen file or record type to read and how to pick the newest match (e.g. House roll calls where `question` starts with "On Motion to Recommit").
- Read from the existing prebuilt per-screen files on the CDN. Do not add new live queries for this.
- The pipeline needs no change if the votes screen file already carries the question text. If it doesn't, add the field in a small separate PR.

## 9. Read the Floor: content work to close it out

- Rename all levels to these final names (decided): `01 Why rules exist`, `02 Separate jobs`, `03 Federal jobs and bills`, `04 Two chambers`, `05 Committees and the floor`, `06H Reading the House floor`, `07H Kill votes`, `06S Reading the Senate floor`, `07S The filibuster`, `08 Workarounds`.
- Rework 04, 06H and 07H to record-first with the existing "Try it" questions as the guess step. 06H keeps the four May 22, 2025 votes on H.R. 1 as its record.
- **Senate path (decided topics, copy still to write):** mirrors the House path.
  - `06S Reading the Senate floor`: who controls the floor, unanimous consent, holds. Record: the H.R. 1 Senate passage, July 1, 2025 (50-50, with changes), hand-picked.
  - `07S The filibuster`: a cloture vote is often the real decision; 60 to end debate vs 51 to pass. Record: a hand-picked cloture vote; fresh ending = newest Senate cloture vote, if the votes data includes Senate roll calls. If it doesn't, hide the fresh block (section 5) until it does.
  - Copy for both levels: draft it, mark it PLACEHOLDER until Craig approves, and keep it in the plain-English style of the House levels.
- Add every term used in Floor levels to the glossary with `plain` and `level` set.

## 10. Visual rules

- Follow the locked app look: receipt style, mono figures and sans sentences, real dark mode.
- Visual language holds: solid = vote, dashed = statement, dotted = forecast. The dotted underline for jargon is text styling, not a forecast mark; keep it thin and in the secondary text color so it doesn't read as a forecast outline.
- Placeholder content must be labeled PLACEHOLDER.

## 10a. Visual kit (Floor)

Craig wants visuals wherever possible. Every level gets at least one visual, built from two shared components. No one-off drawings per level.

**Chamber dots** (`ChamberDots`): reuse the money story's chamber dot layout and party/vote colors.
- Props: chamber (`house` | `senate`), member votes (yea / nay / present / not voting, plus party), threshold line (`majority`, `two-thirds`, `sixty`, or none), state (`hidden` | `revealed`).
- Before the guess: all seats are grey outlines; the receipt block shows the question but hides the result ("? - ?").
- On the guess: dots fill in by vote (short transition, respect reduced motion), the threshold line appears, and the tally shows (e.g. `FAILED 212-216`).
- Tap a dot: the member's name, party and vote; link to their page.

**Bill path strip** (`BillPath`): one horizontal track of steps, e.g. `Introduced > Committee > Rules > House floor > Senate > Conference > President`. A marker shows where this record sits. Steps can be chamber-specific. Labels are glossary terms, so they're tappable (first use per screen).

**Per-level use (Floor):**
| Level | Visual |
|---|---|
| 01 Why rules exist | Bill path strip, simplified (make / enforce / interpret as three boxes) |
| 02 Separate jobs | Same three-box split, with arrows for checks |
| 03 Federal jobs and bills | Bill path strip, marker on Introduced (H.R. 1) |
| 04 Two chambers | Two chamber dot charts side by side, House 435 and Senate 100; both must pass identical text |
| 05 Committees and the floor | Bill path strip, committee step highlighted; veto override line on dots (two-thirds) |
| 06H Reading the House floor | Four chamber dot charts for the four May 22, 2025 votes, each revealed in turn, with the bill path marker moving |
| 07H Kill votes | Chamber dots for the failed recommit (212-216), majority line |
| 06S Reading the Senate floor | Senate dots for H.R. 1 Senate passage (50-50, tie broken) |
| 07S The filibuster | Senate dots with both lines, 51 and 60, on a cloture vote |
| 08 Workarounds | Bill path strip with the shortcut drawn around a step (e.g. discharge petition skipping committee) |

The guess-then-fill pattern applies wherever the level's record is a vote. Visuals follow the locked look and real dark mode. Placeholder data in visuals is labeled PLACEHOLDER.

## 11. Out of scope for now

- Accounts and synced progress.
- Scores, streaks, badges, finish stamps.
- Elections track content (needs an election results source first).
- Money track content (next design pass with Craig).

## 12. Build order (small stacked PRs)

1. Glossary data file and term matcher, with tests.
2. Bottom sheet component and first-use marking, wired into Learn pages only.
3. Visual kit: `ChamberDots` (with hidden/revealed state) and `BillPath`, with tests.
4. Level routes, level page template (header, record, guess, explain, next), localStorage ticks.
5. Track page level list with ticks and the 06 fork.
6. Move Floor content into the template; rename levels; rework 04, 06H, 07H to record-first; add each level's visual per section 10a.
7. Fresh-example matchers for levels that have them.
8. Roll jargon marking out to story, verdict, explore, votes and evidence screens.
9. Senate path 06S and 07S: draft copy as PLACEHOLDER; Craig approves before it goes live.

Site-only PRs run only site checks. No pipeline dry run unless a PR changes fetching. Craig merges.

## 13. Open for Craig

- Approve Senate path copy (06S, 07S).
- Money track design interview (next).
