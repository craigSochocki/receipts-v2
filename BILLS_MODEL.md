# The bills model: identity, details, amendments

How bills, roll calls and votes should be modeled. Design approved
by Craig on Dec 9, 2026, after a before-and-after review and a
worked preview on H.R. 1 of the 119th Congress. **All three
steps are built (step 3 on Dec 21, 2026).**
README.md describes the model as it stands today; this note is the
spec for changing it. It changes no screen and no number a visitor
sees.

## Why

Three problems with the model as built:

1. **The bills table does not cover the history that points at
   it.** Roll calls reach back to the 115th Congress, but bill
   details are fetched for the sitting Congress only, so
   `roll_calls.bill_key` resolves only in the 119th. Joins against
   earlier Congresses drop rows silently.
2. **The swipe rule shapes the votes table.** Published votes
   exist only for roll calls the swipe rule counts. That is a
   product decision stored as a fact-table filter: a member's
   cloture and procedural positions are in the raw files but never
   published, so the record has holes shaped by a presentation
   rule that can change.
3. **Amendments are not an entity.** Amendment votes get their own
   swipe cards, yet an amendment's number and purpose ride as
   columns on the roll call, and a Senate amendment vote cannot be
   keyed to its bill at all: the Senate file names the amendment's
   target in a field that is not staged, so those roll calls carry
   a null `bill_key`. On Jul 1, 2025 the Senate took 13 amendment
   votes on H.R. 1, including the substitute that replaced the
   bill's whole text. Every one of them is unreachable from the
   bill today.

## The model

**bills** — identity only, one row per bill: `bill_key`,
congress, bill type, bill number, and the title as the vote files
print it. Built from the House Clerk and Senate vote files for
every Congress they cover, so every roll call's key resolves.
Never built from GovInfo.

**bill_details** — the GovInfo Bill Status record, one row per
bill: titles, CRS summary and its date, policy area, sponsor
Bioguide ID, cosponsor count, introduced date, latest action, and
the record's URLs. This is today's bills table, renamed and
re-pointed at the identity table. A row exists only for a Congress
that has been fetched; a missing row means not fetched, never no
such bill.

**amendments** — one row per amendment offered to a bill:
`amendment_key`, `bill_key`, chamber, amendment number, sponsor,
purpose. The key is congress, chamber and the amendment number as
filed: `119-s-2360` is Senate amendment 2360 of the 119th Congress
(`h` for the House). The row also carries the amendment's item in
the parent bill's GovInfo Bill Status file — `description`,
`billstatus_purpose` and `billstatus_number` — joined through the
recorded vote the item itself claims, never through amendment
numbers: the House Clerk's amendment number and GovInfo's H.Amdt.
number are different numberings of the same amendments. The Senate keys an amendment to its bill
through the vote file's amendment-to-document field, staged as
part of this work and parsed with the same bill_key rule as any
printed document. The House file prints no amendment number in the
fields staged today; staging it, or keying a numberless House
amendment by its roll call, is settled in the first build step,
not guessed here.

**roll_calls** — as today, plus `amendment_key` (null on votes
that are not on an amendment). The amendment number and purpose
columns retire into amendments; screens that show a purpose read
it from there.

**votes** — every roll call's positions, not only the counted
ones. The normalized position is null where the filed value is not
a position (a Speaker election prints a name); `position_as_filed`
always keeps what the file prints. An unrecognized wording is
never guessed into a position.

## What does not change

- `bill_key` and the macro that builds it from a printed document.
- `roll_call_kinds` as the one home of the swipe rule, and
  `swipe_kind` as a roll call attribute.
- The swipe deck: `swipe_bills` still gates on `bill_lobbying` and
  ranks as today. It filters on `swipe_kind` at read time, which
  is where the counted-only rule now lives, along with the screen
  models: roll-calls.json and member-votes keep showing counted
  votes, unchanged in shape.
- The Parquet archive as the store. D1 inclusion is Craig's call
  of Dec 9, 2026: bills and roll_calls load into D1 as serving
  tables for the ask box; votes did not (its roughly three
  million rows and their initial load did not fit the free
  tier's write budget). Workers Paid, taken the same day,
  reopened that call, and Craig's Dec 21, 2026 call supersedes
  it: votes loads too, as step 3's fourth PR, so the ask box can
  answer member-vote questions on every roll call. Its first
  load spans about two nights of the 2,000,000-row daily write
  budget and resumes by design. The bills/roll_calls load was
  folded into this remodel (Craig's sequencing call, Dec 9,
  2026): it landed with step 2 of the build order, against the
  split shape, so identity and details both load and D1 never
  carries the combined table.

## Build order

Each step is its own pull request, in this order:

1. Stage the Senate amendment target field; build amendments from
   both chambers' files; point `roll_calls.amendment_key` at it.
   Built Dec 9, 2026. Settled there, as this note left open: the
   House keys an amendment by the Clerk's amendment-num as filed,
   and the Senate's sponsor is not staged, because the vote file's
   amendment block does not print one.
2. Build bills identity from the vote files; split today's bills
   into bills and bill_details. The D1 load of bills (identity and
   details) and roll_calls lands in this step. Built Dec 9, 2026.
3. Publish votes whole; move the counted-only filter from the
   votes model into the screen models that need it. Built
   Dec 21, 2026, as a three-PR stack: roll_call_kind added beside
   swipe_kind (the precise kind VERDICT.md's build order asks
   step 3 for), the counted-only filter moved into the consumers
   that lacked one, then votes published whole — with position
   nullable and assert_vote_positions_recognized holding the
   loud failure the not_null contract used to give: a null
   position stands only on a Speaker election, where the filed
   value is a name, and any other unrecognized wording fails
   the build naming it.

## Open

- Whether GovInfo fetches extend to closed Congresses is a
  fetch-scope decision, separate from this model. The split above
  is what makes it a fetch decision instead of a remodel.
- Amendment sponsor: the Senate file's amendment block names the
  sponsor. Stage it in step 1 if it reads cleanly; otherwise
  amendments carry the sponsor as printed until it does.
