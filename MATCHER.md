# Matching results to candidates: the design

The results file names people as they appeared on the ballot;
the roster names them as they filed with the FEC. Joining the
two is the matcher. The exact-token join live today matches
751 of 1,808 federal ballot rows. This design replaces it.
It is being built on the `matcher` branch as an experiment:
if the review workflow below proves to be more machinery
than it is worth, the branch is abandoned and review falls
back to a digest in chat.

Status: built on the matcher branch and merged to master
on Dec 4, 2026. The live join is the matcher's.

Audit, Dec 4, 2026: the 60 judgment matches (47 overrides,
13 scored under 1.0) were checked against witnesses outside
the two name lists. 56 are attested by the candidate's own
principal committee name, an FEC field the matcher never
reads; the other 4 are listed in their races by Wikipedia,
two with vote counts identical to the pin. None was
contradicted. The certified reconciliation remains the
FEC's Federal Elections 2026, expected summer 2027.

## Shape

`results/matcher.py` holds pure functions: Results grouped by
race, plus the roster Candidates, in; matches and staged
proposals out. `exporters/results.py` calls it and does the
writing. The model does not change: a match is derived data,
produced at export time. The pin is never written to.

## The pipeline, per race

The pool is the roster candidates filed for the race's seat:
same state, office, and district.

1. Overrides first (below). An override claims both sides of
   its pair and is never re-litigated.
2. Exact token match, today's join.
3. Scoring, for what is left. Both names are normalized
   first: initials and single-letter tokens dropped,
   generational suffixes set aside, and a quoted ballot
   nickname yields an alternate form, scored as well, with
   the better result kept.
4. The surname is a gate, not part of the score: surnames
   unequal after normalization, the pair is never scored.
   The variance between ballot and filing lives in the
   given name; the score judges that.
5. The score is a string-similarity ratio from `difflib`,
   standard library, so the repo gains no dependency.
6. Party is a veto, not a key: a pair whose parties disagree
   is staged whatever its score. Democratic and Democratic
   Farmer Labor count as agreeing; the file prints D for
   both. Other and blank state no party at all, so they
   cannot disagree — calibration showed nearly every
   "disagreement" was one side's Other against the other
   side's named party.
7. Assignment is greedy by score and one-to-one. A pair is
   staged instead of matched when it falls below the
   threshold, or when the runner-up for the same ballot row
   is within the margin.

A diminutive table was deliberately absent from the first
build. The first staged queue was the evidence against that
call: Craig's review found nearly all of it was matches, and
the queue's differing first names were a textbook list of
diminutives. The matcher now canonicalizes them — a small
table in matcher.py, every entry attested by a real pair in
the data — treats one side's given names containing the
other's as a full match, and lets a score at the floor match
when no rival is close.

## Calibration

The threshold and margin are measured, not guessed, before
the exporter swap: score the pairs the exact join proved
and every wrong pairing inside the same pools, and set both
constants in the gap. The numbers are recorded in a comment
beside the constants in matcher.py. Calibrated Dec 4, 2026:
the constants stand at 0.85 and 0.05; the calibration's real
yield was four fixes (Senate pools ignore district, curly
quotes carry nicknames too, a first-given-name scoring form,
and the Other rule above).

## Overrides

`results/match_overrides.py`, mirroring fec/name_overrides.py:
keyed by race and the ballot name exactly as published,
valued with the candidate ID, one comment per entry saying
why. Added one at a time, from the staged queue, on Craig's
approval — the admission discipline of the name overrides.

## The report

The exporter writes `data/results/2026/general/match-report.md`
beside the pin, committed, so match state is versioned and a
pin refresh shows its effect as a diff. Three sections:
matched, counted by route (override, exact, scored), with
every scored match listed with its score, so auto-matches
stay auditable; staged proposals, the review queue; and
unmatched ballot rows grouped by race with counts, so a
state's write-in conventions read as one line, not a flood.
The checks workflow's regeneration diff extends to the
report.

## Review, through GitHub

A workflow, match-review.yml, runs when a push touches
data/results/, and by hand. It runs the exporter, commits
report and results changes the way the refresh bot does,
then maintains one standing issue, "Match review queue":
the staged proposals as checkboxes, edited in place, with a
comment when the queue changes, and closed when the queue
empties. The upkeep logic lives in a small Python script the
workflow calls, not in YAML. The workflow's own token, scoped
to this repo, is the only credential.

Phase one: Craig rules on the issue; the checks are then
translated into override entries and pushed, which reruns
the workflow and shortens the queue. Phase two, only if the
format proves stable: the workflow reads the checkboxes
itself. Parsing them wrong would be silent, so it has to
earn its place.

## Build order

1. matcher.py with synthetic tests; the exporter untouched.
2. The calibration run; its numbers reported before step 3.
3. The exporter swap: results.json gains candidate IDs and
   the new join counts; the report lands.
4. match-review.yml and its script.
