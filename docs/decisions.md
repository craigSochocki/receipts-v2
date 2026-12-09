# Decisions

Settled calls, newest first. Each entry names the decision and
where it is specified in full.

## Learn feature — 2026-12-09

From the design interview with Craig; full plan in
`docs/plans/2026-12-09-learn-design.md`.

1. **Course or inline help: both, linked.** Learn has a course
   of tracks, and jargon anywhere in the app opens short help
   that links into the matching level.
2. **Shape of a level: record first.** A level opens on a real
   record, asks for one guess, explains, then sends the visitor
   to the record.
3. **Level names: two-digit number plus topic** (e.g.
   `07 Kill votes`). The school-age labels (Toddler,
   Kindergartner, etc.) are dropped.
4. **Progress: quiet ticks in the browser** (localStorage).
   No account, no score, no finish stamp.
5. **House and Senate: keep the fork at level 06** —
   `06H 07H` and `06S 07S`, rejoining at `08`.
6. **Jargon tap: bottom sheet.**
7. **Which words are marked: only a term's first use on each
   screen**, with a dotted underline.
8. **Examples: a hand-picked teaching record inside the
   lesson, plus a fresh one at the end** — the newest matching
   record from the nightly data.
9. **Guess step: one guess, then reveal** the answer and why.
   No retry, no score.
10. **Next track: close out Read the Floor first, then
    Money** (it can open on FEC filings the pipeline already
    fetches), **then Elections.**
11. **Senate path: mirror the House path.** 06S reads the
    Senate floor (unanimous consent, holds, who controls the
    floor); 07S shows the filibuster, where a cloture vote is
    often the real decision (60 vs 51). Copy is drafted and
    marked PLACEHOLDER until Craig approves it.
12. **Level name style: short topics, not questions.** The
    final Floor names are in the plan's section 9.
13. **Visuals wherever possible, from one shared kit:**
    chamber dots (reused from the money story) and a bill
    path strip. See the plan's section 10a.
14. **Dots and the guess: chamber dots stay grey until the
    guess, then fill in with the vote.** The fill is the
    reveal.
