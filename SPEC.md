# The Receipts: Product Spec

Last updated Dec 9, 2026.

## Overview and vision

The Receipts answers one question for a voter: does my politician deserve another term? Money is the hook; the record is the product.

The site has three front doors. The **funding story** teaches who funds Congress, from seat basics to the hidden money coalitions that cut across party lines. The **verdict** lets a visitor react to real bills and get a personal score for their own member, with money tied to every vote. **Learn** teaches how it all works — how the floor runs, how elections go, how the money moves — as progressive ladders that end on the real record; it is specified in READ_THE_FLOOR.md (Craig's call, Dec 9, 2026, amending the earlier two-door decision). Every verdict expands to its evidence, and every piece of evidence taps through to the filing or roll call behind it.

This spec covers the voter-facing product decided on Dec 6, 2026, and is written for the `receipts-v2` repo. It builds on what v2 already has: pinned FEC bulk files, the exporters that turn them into JSON in `docs/`, the Person / Candidate / Race / Result model, and the Astro site with its receipt front page, Candidates, Results, Data sources and Methodology pages. `VISION.md` and `AGENTS.md` stay in force and win any disagreement.

This spec describes the destination. `VISION.md` builds one layer at a time (money, then votes, outcomes, perception, promises, the guide) and finishes each before the next starts. Each feature below names the layer it needs, so it can be built when that layer lands.

The verdict is personal. It comes from the visitor's own stated values, measured against an objective record. The site never tells a visitor what to value, with one fixed exception covered under Hard lines.

## Hard lines and principles

These rules hold on every screen and override any feature in this spec.

1. **Never tune verdicts toward fascist or far-right authoritarian ends.** Votes against democracy itself (elections, courts, peaceful transfer of power) always count against a member, whatever the visitor rated. They appear in their own labeled box, apart from the visitor's matches.
2. **Filings are ground truth.** FEC filings, roll calls and lobbying disclosures are the record. OpenSecrets and similar sites are cross-checks only.
3. **Exact figures.** Money shows to the dollar from the filing, never rounded into a headline the filing does not support. Money is integer cents. Money types are never blended: individual, corporate PAC, AIPAC direct and UDP benefit stay separate.
4. **Every claim taps through.** Each reason, count and figure links to the vote, filing or disclosure behind it. A claim with no source does not ship.
5. **Placeholder data is labeled.** Mockups and design previews carry a visible PLACEHOLDER DATA tag on any sample figure. The live site never shows placeholder data: a section with no data yet says so, as VISION.md requires.
6. **Three kinds of truth, drawn three ways.** A vote is solid, a statement is dashed, a forecast is dotted. They are never shown in the same style.
7. **A flag is a money fact, not a character judgment.** Copy says what the money was, never what kind of person took it. UDP spending is described as spending to help a member, never as money they took. Corporate PAC money below a tier's threshold is "below threshold", never "clean".
8. **Plain English first.** Jargon (PAC, roll call, FEC filing, dark money) is explained the first time it appears, then defined fully on the Methodology page.

## Audience and platform

The first visitor is a casual voter on a phone who knows nothing about how Congress works.

| Item | Decision |
| --- | --- |
| Visitor | Casual voter checking their own representatives. Journalists and researchers are secondary. |
| Arrival | The home page, often from a link shared on social media |
| Device | Phone first. Every layout is designed at phone width, then widened for desktop. |
| Prior knowledge | None assumed. The story starts with what a seat is. |
| Offices | Congress (House and Senate) first. The data model must allow more offices later: President, governors, state legislators, local officials. |
| Candidates | Incumbents and challengers, including first-time candidates with no voting record |
| Saving | Bill ratings and zip code live in browser storage. Accounts come later. |

Phone rules: 44px minimum tap targets, no sideways page scroll (the bill swipe is a contained carousel), bottom sheets for drill-downs, and reduced-motion support for every animated step.

## Visual language

Line style tells the visitor how much to trust what they see.

| Style | Means | Used for |
| --- | --- | --- |
| Solid outline | A vote they cast, or a filed contribution | Voting records, roll calls, FEC money |
| Dashed outline | Something they said | Campaign statements, promises, challenger positions |
| Dotted outline | A prediction | Forecasts of upcoming votes |

Other marks:

- **Seat dot:** one dot per seat in the chamber charts. Mockups used one dot per about five seats; the build's dot scale is an open question.
- **Party speck:** once seats regroup by money bloc, party shrinks to a small speck in the center of each dot. In greyscale mockups dark meant Republican and light meant Democrat; the build uses the site's red and blue, with the speck still readable in greyscale.
- **Hollow vs solid dot:** hollow is individual money; solid is PAC, corporate and dark money.
- **PLACEHOLDER DATA tag:** a dashed-border label at the top of any screen showing sample figures.

### Look and feel

Decided Dec 6, 2026, starting from v2's receipt styling. The prototype at `site/public/prototype/` shows all of it.

- **Two surfaces:** the landing page, verdict and share card are receipt slips (torn top and bottom edge, spaced mono "THE RECEIPTS" header, "FILED THRU mm/dd/yyyy" footer). Evidence screens are plain ledgers: rows, exact figures, and a linked filing ID under each row (for example "FEC SA11AI · #…").
- **Type:** mono for figures, sans for sentences.
- **Color:** one red for Republican, the PAID stamp, funder-sided ledger rows and the NOT FOR YOU verdict. Blue for Democrat. Party dots carry a "$" for members who sided with funders more often than voters.
- **Modes:** real dark mode; the receipt card goes dark too.
- **Motion:** none for the receipt, which appears at once. Rating bills uses swipe cards (right For, left Against, down Skip) with an ink FOR/AGAINST stamp.
- **Verdict stamps:** EARNED IT (green round seal with a check), ON NOTICE (yellow taped notice slip), NOT FOR YOU (red rectangular stamp), with the match % under the stamp.
- **Wordmarks:** a stamp badge (icon, avatar, favicon), "The Receipts." in heavy sans with a red period (site header), and the spaced mono receipt header.
- **Other marks:** anti-democracy box between red double rules; promises marked VOID (struck through in red), KEPT or PENDING; forecasts in dotted outline; filter chips as pills; empty state is a grey NO RECEIPTS YET stamp with dashes instead of $0.00.

## Site map

The home page offers three front doors (the third added Dec 9, 2026, superseding the earlier "no third door" line): exploring the data lives at the end of the funding story, and learning how the system works lives in Door 3.

- **Home**
  - **Door 1: Funding story** (open to everyone, no input needed)
    - Steps 1 to 11, ending on the verdict question
    - **Explore** (the last step becomes interactive)
      - Explorable chamber: filter chips, ask box, tap a bloc for its member sheet
      - Tab: Members (sortable table)
      - Tab: Donors (whole donor web, search above it)
      - Tab: Bills (Upcoming with forecasts, Decided with "Who got their way?")
  - **Door 2: Verdict** (react first, then see the record)
    - Rate up to 5 bills, enter zip, see result
    - Evidence screen per reason
    - Challenger comparison
    - Member record: full votes and the full promises list
  - **Door 3: Learn** (open to everyone, no input needed; specified in READ_THE_FLOOR.md)
    - Track 1: Read the Floor (shared levels, then a House path and a Senate path)
    - Track 2: How Elections Work
    - Track 3: How the Money Works
    - Watch-along: a day's floor schedule, decoded, fed by the Forecasts data
- **Methodology**, plus Candidates, Results and Data sources (all already built)

The funding story's last step links to Door 2, so a visitor who starts with the money ends at the verdict. v2's existing pages (the receipt front page, Candidates, Results, Data sources, Methodology) stay; how the receipt front page and the funding story share the home page is an open question below.

## Door 1: The funding story

The funding story is a scrolling explainer built on one picture that transforms. The same seat dots stay on screen for all 11 steps; scrolling moves them, recolors them and regroups them. Nothing cuts to a new chart.

| Step | What the picture does | What the visitor learns | Data |
| --- | --- | --- | --- |
| 1. Your seats | Dots line up: 435 House, 100 Senate | You vote for these seats | Seat roster |
| 2. The chamber | Dots sit in two chamber arcs | How each chamber is laid out | Seat roster |
| 3. Party | Dots take party shading | Who holds which seats | Terms, party |
| 4. Total money | Dots grow by money raised | How much flows into Congress | FEC totals |
| 5. Money by party | Totals split by party | Which party raises what | FEC totals by party |
| 6. Kinds of money | Dots split hollow (individual) vs solid (PAC, corporate, dark) | Not all money is the same | FEC money by type |
| 7. Clusters | Dots leave party seating and gather into clusters the data finds | Members group by shared funders, across parties | Clustering on shared funders |
| 8. Named blocs | Clusters get names: AIPAC/UDP, crypto, defense, pharma, mostly individual | Who the groups are | Bloc definitions |
| 9. Votes | Swipe sideways through key bills; each bloc splits into yes and no piles | Blocs vote together | Roll calls |
| 10. Blocs in the chamber | Chamber re-seats with each bloc as one contiguous wedge; party is a speck in each dot | Money coalitions sit across the aisle | All of the above |
| 11. The question | Picture settles; "Does my politician deserve another term?" | Leads into Door 2 | None |

### Behavior

- Scroll drives the steps. Mockups used a slider as a stand-in; the build uses scroll position.
- Step 9 is the one horizontal interaction: a contained swipe carousel, one bill per card, with the piles re-sorting on each swipe. Vertical scroll resumes after the last bill.
- Clusters come before named blocs (step 7, then step 8): "groups appear, then here's who they are."
- Within each wedge in step 10, Democrats sit first so the party mix reads at a glance.
- Captions explain jargon the first time it appears (PAC, dark money, roll call).
- After step 11, the chamber from step 10 becomes the Explore view.

### States

- **Loading:** static step 1 picture with caption, so the page reads before scripts finish.
- **Reduced motion:** dots jump between positions with no tweening; every step stays readable as a still.
- **No data for a bloc or bill:** the bloc or bill is left out of the step, never shown as zero.
- **Partial cycle:** current-cycle money is labeled partial, with each data family's cutoff, as VISION.md requires.

## Explore (end of the funding story)

When the story ends, the bloc chamber from step 10 becomes a tool the visitor can filter, question and drill into. Three tabs sit under it.

### Explorable chamber

- **Filter chips:** chamber (House, Senate), bloc, party. Matching seats light up; the rest dim. Chips combine.
- **Ask box:** the visitor types a question; the answer lights up seats on the chart and lists evidence links beneath it. Answers appear on the chart, not as a plain list. Open-ended questions need a server or AI service (see Hosting). Until then, the box offers a fixed set of sample questions with precomputed answers.
- **Tap a bloc:** a bottom sheet slides up over the dimmed chamber, with the bloc's wedge highlighted.

### Bloc sheet

- Header: bloc name, member count, party split (X D, Y R), exact total from the bloc.
- Rows: every member in the bloc, sorted by money from the bloc (highest first). Each row shows the party speck, seat and exact amount.
- Links at the bottom: **Who funds them** (opens Donors, filtered to the bloc) and **How they vote** (opens Bills, filtered to the bloc's votes).
- Tapping a member opens their record.

### Tab: Members

A sortable table of every member. Default sort is total raised. Columns are a starting set (name and seat, total raised, top bloc) and can grow; the Candidates page roster, with its money columns and marks, carries over.

### Tab: Donors

- Opens on the **whole donor web**: top donors as squares, members as circles with party specks, lines for money. Thicker lines mean more money. Clusters show up as knots; lines between knots are members funded across blocs.
- Only top donors are drawn, so the web stays readable on a phone. The cutoff is set in config.
- Tap a donor or member to light up its connections; tap again to see the money and the filing link.
- Search sits above the web: type a company or PAC, pick it, and the web centers on it.

### Tab: Bills

Two views, Upcoming and Decided. See Forecasts and Voters vs funders below.

### States

- **No filter match:** the chart dims fully and says "No seats match these filters" with a Clear link.
- **Ask box, no answer:** "We can't answer that from the filings yet", with the sample questions shown.
- **Search, no donor found:** "No donor by that name in the filings".

## Door 2: The verdict

The visitor reacts to real bills first, then sees how their own member measures up. They cannot browse the member's record before reacting; the funding story stays open to everyone.

### Flow

1. **Rate bills.** Up to 5 real bills, one card at a time. Each card gives the bill's name, what it does in one plain sentence, and three choices: Support, Oppose, Skip.
2. **Skip is allowed.** A skipped bill is not replaced. The score rests on however many bills were rated. If all five are skipped, the result screen shows the record without a match score.
3. **Enter zip.** The zip code finds the visitor's House member and both senators. A zip that spans more than one district asks the visitor to pick.
4. **See the result.** One result per member, House member first.

Ratings and zip are saved in browser storage, so a returning visitor lands back on their result. A Start over link clears them.

### Result screen

Top to bottom:

| Block | Content |
| --- | --- |
| Header | Member name, district or state, whether they are running again |
| Match score | "Matches you: X%" with "on N bills you rated" |
| Voters vs funders tally | "When voters and funders disagreed: Funders X, Voters Y" (times they sided with each). Taps through to those bills. |
| Promises line | "Kept X of Y promises they've voted on", tapping through to the full list |
| Money ladder line | One line: the member's rung, plus any AIPAC/UDP amount |
| Anti-democracy box | Separate and labeled. Lists any vote against democracy itself, which counts against the member regardless of the visitor's ratings. Hidden when there are none. |
| Reasons | One per rated bill (see below) |
| Forecast block | Dotted, below the record: the next 3 bills on the floor schedule, each with the member's likely vote and a one-line why, then "See all" and the track record link (Dec 7). Never changes the stamp or score. |
| Challengers | Link to compare with challengers in the same race |

### Each reason

One short reason per rated bill, each tapping through to its evidence screen:

- The visitor's stance and the member's vote (solid)
- Who funded the member on that issue: the bloc and the exact amount
- What those funders wanted (from lobbying disclosures)
- Whether the member sided with them

### States

- **Member has no vote on a rated bill** (not yet in office, absent): the reason says so and the bill is left out of the score.
- **Challenger-only race view:** see Challengers.
- **Returning visitor:** result shown from saved ratings, with a note if any bill's status changed since.

## Supporting screens

### Evidence screen

One screen per reason proves the whole claim. It opens from any reason and has three parts:

1. **The vote:** how the member voted, the date, the bill's result (passed or failed, with the tally), the visitor's stance, and a link to the roll call.
2. **Money with a stake in this bill:** the funder bloc and its exact total, from N contributions in a stated cycle. "Show all N" lists every contribution, each linked to its FEC filing.
3. **How we know what funders wanted:** each funder's lobbying position on the bill, linked to its lobbying disclosure.

Footer: "Every figure here comes from the linked filing" and a last-updated date.

### Challengers

Challengers are compared with the incumbent on the same bills the visitor rated.

- The incumbent shows votes in solid boxes, with the match score and the voters vs funders tally.
- Each challenger shows stated positions in dashed boxes, each linked to where it was said, plus their top funder and exact amount.
- A challenger's match reads as a count ("3 of 4 stated positions match you"), never a percentage, so it never looks as solid as a voting record.
- A bill with no known position shows "No stance found". It is never hidden.
- A legend reads: "Solid = a vote they cast. Dashed = something they said."

### Promises vs votes

A member's campaign statements from before they were elected, checked against how they voted after.

- **In the verdict:** one line, "Kept X of Y promises they've voted on".
- **On the member's record:** the full list with counts for Kept, Broken and No vote yet.
- Each promise pairs the dashed statement (with its source) with the solid vote or filing that settles it. A promise about money can be settled by a filing, not only a vote.
- **Promises come from every campaign** for the seat, each labeled with the year of that run. Older campaigns' words come from Internet Archive captures of the campaign site from that run, plus press releases and debate transcripts still online.
- **The settling vote** is final passage in the member's own chamber. Procedural votes and amendments on the bill are listed under the promise and never scored *for the promise* (Dec 7). Procedural votes score separately in the verdict under their own rule (see Procedural votes, Dec 9).
- **The window:** a promise covers the term right after the campaign it was made in. Made again in a later campaign, it carries into that term too (Dec 7).
- A challenger who wins keeps their stances as promises for the term they won.
- **Why we paired these** opens the reasoning behind each pairing. Pairing takes judgment, so the reasoning is always shown.
- **Flag this pairing** lets a visitor report a pairing they think is wrong. To stay free, it opens a prefilled GitHub issue on the repo.
- Promise sources: campaign sites, speeches, social posts and press releases.

### Forecasts (Bills tab, Upcoming)

- A list of bills on the House or Senate floor schedule. Tapping a bill shows a dotted chamber of likely votes by bloc.
- Below it: the visitor's member's likely vote, with a one-line why built from the rule's inputs (never written by an AI).
- **Sources:** the House's weekly "Bills This Week" schedule file (docs.house.gov) and the Senate Daily Press Gallery's floor log, each saved with a copy behind every forecast (Dec 7).
- Everything predicted is drawn dotted and kept apart from the record.
- The verdict also shows a dotted forecast block below the record: the next 3 bills by floor date, each with the member's likely vote and why, then "See all" and the track record link. It never changes the stamp or the match score (Dec 7).
- A link to the forecast track record: how often past forecasts were right, overall and per member, beside how often "party line alone" would have been right. Wrong forecasts show grey.

### Voters vs funders (Bills tab, Decided)

- Heading: "Who got their way?", counted only on decided bills where voters and funders wanted opposite things.
- Scoreboard: Funders won X, Voters won Y.
- One row per bill: poll support (with source), visitor support, what funders lobbied for (with disclosure link), the outcome (with roll call link) and who won.
- Poll support and visitor support are always labeled apart. Footnote: "Polls = public polling, cited. Visitors = people who rated this bill here, not a scientific sample."
- The same comparison per member feeds the verdict's voters vs funders tally.

## Scoring rules

The verdict shows separate components, never one blended number, so every input stays auditable. One exception, Craig's call on Dec 7: a published rule lets broken promises drop the stamp one level, and the stamp says why (see Promises kept). Each formula is published and versioned on the Methodology page. Each rule lives in one place in the pipeline, with a TypeScript mirror in `site/src/lib` and tests matching the Python, as v2 already does for money formatting.

### Match score

- A rated bill **matches** when the visitor chose Support and the member voted yes, or Oppose and the member voted no.
- Skipped bills, and bills the member did not vote on (absent, not in office, present), are left out.
- Score = matches ÷ counted bills, shown as a whole percent with "on N bills you rated".
- With zero counted bills, no score is shown.
- Funders' money never changes the match score. Money is shown beside each vote instead.

### Procedural votes (Dec 9, 2026)

Craig's call, made in the Read the Floor spec (READ_THE_FLOOR.md, where the full rule lives): procedural votes are included in the verdict, carefully weighted and only in context. They are never scored *as* passage votes, and the promises rule below is unchanged: a promise still settles on final passage alone.

- Procedural votes form a **separate component** of the votes factor, shown as its own line with its weight stated, never blended invisibly into the passage score.
- A procedural vote scores only when it passes the **context gates**: it was a terminal gate (the measure died or advanced there), the member cast no later passage vote on the same measure that supersedes it, and the measure's text did not materially change after it. The context is displayed with the score.
- **Weights** (passage = 1.0): terminal cloture on passage, or a successful motion to table the bill itself, 0.5; motion to table an amendment, or motion to recommit, 0.35; vote on the rule, or on the previous question, 0.25; cloture on the motion to proceed, 0.15. Anything else is evidence only.
- **Caps:** the procedural component is at most 25% of the votes factor's weight, and procedural votes alone cannot drop a stamp more than one level, with the stamp saying why — the same one-level limit as broken promises.
- Where the values-weighted verdict blend applies, procedural votes sit inside its votes factor under this cap, not as a separate dial.

### Anti-democracy votes

- A fixed, published list of roll calls counts as votes against democracy itself.
- A member's vote on the wrong side of any listed roll call appears in the anti-democracy box on every verdict for that member, whatever the visitor rated.
- The box is labeled as a fixed rule the site applies, separate from the visitor's own reactions.
- Proposed default: the box stands beside the match score and does not change the percent, so the percent stays purely the visitor's values. (Open question below.)

### Voters vs funders tally

Replaces the earlier "voted with funders X of Y" count.

- A decided bill **qualifies** for a member when (a) a bloc that funded the member took a lobbying position on it, and (b) public polling showed majority support for the opposite position.
- On a qualifying bill, the member **sided with funders** if their vote matched the lobbying position, and **sided with voters** if it matched the poll majority.
- Shown as "When voters and funders disagreed: Funders X, Voters Y".
- Proposed default: the per-member tally uses cited polls only; visitor ratings appear only on the Decided tab, labeled apart. (Open question below.)

### Promises kept

- Y = promises with at least one settling vote or filing. X = those marked kept.
- "No vote yet" promises are listed but not counted.
- Money pledges ("no corporate PAC money") are settled automatically by the Clean rule, from filings (Dec 7).
- When more than half of settled promises are broken, with at least 3 settled, the stamp drops one level (Dec 7). The new stamp has a small line under it, "Dropped a level: broke 3 of 5 promises", which taps to the promises list. NOT FOR YOU can't drop; it shows "Broke 3 of 5 promises".
- A promise settles on the member's final-passage vote in their own chamber, during the term it covers (see Promises vs votes). Absent or present votes leave it unsettled.
- Each kept or broken mark is a curated pairing with written reasoning, stored as data, never inferred at runtime.

### Money ladder

The objective money rating, kept beside the personal score. Proposed mapping to v2's money marks, from the top rung down:

1. **AIPAC/UDP:** any AIPAC direct dollar, or any UDP benefit (spending for them or against their opponent). Today these earn the AIPAC and TARGET pills. Any amount puts a member here.
2. **Corporate PAC:** corporate PAC money above the active tier's thresholds (Strict, Balanced or Lenient). The tier presets are unblocked in v2 but not built yet.
3. **Below threshold:** some corporate PAC money, below the thresholds. The amount is always shown.
4. **Clean:** money on file and none of the tracked kinds kept: no dollar kept from a corporate PAC or AIPAC (earmarks included), and no outside spending for the member or against their strongest opponent by anyone but a party committee. A gift refunded in full is excused; party spending shows but never counts. Two marks use this one definition: Clean for the current term and Career Clean for all FEC history (rules/README.md).
5. **No rung:** no money activity at all, shown today as a dash.

The ladder reads the current cycle, labeled partial, until a second cycle lands and the cycle question in VISION.md is answered.

### Forecasts

- **Starting point (House):** the schedule's own sort. Bills under suspension of the rules start at both parties yes; bills under a rule start at majority yes, minority no (Dec 7). This is checked against House roll calls since 2017 before it is locked.
- **Starting point (Senate):** the majority leader's party yes and the other party no; both parties yes when the bill has cosponsors from both. (Claude's call, flagged in the step 5 plan.)
- **What moves it:** the member's own breaks with their party on final-passage votes in the same Congress.gov policy area, this Congress and last. More than half of at least 3 such votes flips the forecast. When they broke a third to half of the time, a letter on the other side from a funder that backed them flips it (Dec 7).
- Each forecast stores its inputs, so the screen can show "why".
- Forecasts are logged before the vote and never edited. The one scored is the last logged before the roll call.
- After the vote, each forecast is scored right or wrong on final passage in that chamber for the track record. Absent and present votes are left unscored.
- The model is a deliberate first version; its method is published and versioned like every other rule.

## Data and sources

Money is built; most other data is new. Each new source follows v2's file-family pattern: a pinned source with a SOURCE.md note, a reader, and an exporter writing JSON to `docs/` with a schema in `site/src/lib/schemas.ts`. Joins use v2's keys: PersonId (minted, with Bioguide and FEC IDs on the crosswalk), FEC CandidateId, CommitteeId, roll call (congress, chamber, number) and bill (congress, type, number). No join depends on a name.

| Data | Source | Feeds | Layer | v2 status |
| --- | --- | --- | --- | --- |
| Money by candidate | FEC bulk files (pinned) | Story steps 4 to 6, ladder, Members, bloc sheets | 1 Money | Built: `money.json`, `roster.json`, `spotlights.json` |
| Committee and donor detail | FEC individual contributions, committee transactions | Donor web, clusters, evidence "Show all N" | 1 Money | Pinned; largest files held on the build machine only; needs a per-donor export |
| Bloc definitions | Published list of committees and industries per bloc | Story step 8, bloc sheets, reasons | 1 Money | AIPAC and UDP built; crypto, defense, pharma and others need definitions |
| Data-found clusters | Computed from shared funders | Story step 7 | 1 Money | New; method to be published |
| Members, seats, party | congress-legislators (crosswalk seed) | Story steps 1 to 3, chamber charts | 2 Behavior | Person and Member designed, not built |
| Roll-call votes | House Clerk and Senate roll-call records | Story step 9, verdict, evidence, promises | 2 Behavior | RollCall, Vote, Bill designed as a later layer |
| Bills and summaries | Congress.gov | Bill cards, Bills tab | 2 Behavior | New |
| Lobbying positions | Senate LDA lobbying disclosures | "What funders wanted", voters vs funders, forecasts | 2 Behavior | New |
| Anti-democracy roll calls | Curated, published list | Anti-democracy box | 2 Behavior | New |
| Forecasts and track record | Computed | Bills tab, Upcoming | 2 Behavior | New |
| Election results | Call the Map, OpenElections | Challengers, Results page | 3 Outcomes | 2026 general and Michigan primary built |
| Challengers | FEC candidate master | Challenger comparison | 3 Outcomes | Candidacies built |
| Public polls | Cited public polling on specific bills | Voters vs funders | 4 Perception | New |
| Statements and promises | Campaign sites, floor speeches, social posts, press releases | Promises, challengers | 5 Promises | New |
| Zip to district | Census zip-code-to-district relationship files | Verdict zip step | 6 Guide | New |
| Visitor ratings tally | Visitor ratings, aggregated | Decided tab | 6 Guide | Needs a server |

### Data rules

- Every row carries its source and an as-of date, so every screen can link to proof.
- Pinned files feed the dataset; APIs only audit it, as VISION.md requires.
- Lobbying disclosures often name a bill without a clear yes or no. A position counts only when the disclosure states it; otherwise the funder is shown as "lobbied on this bill" with no position, and the bill does not qualify for the voters vs funders tally.
- A lobbying registrant must be matched to the FEC committee or donor it belongs to. Each match is recorded as data with its source, like the matcher's overrides.
- Statements are stored as filed: person, source, date, exact text, URL. A paraphrase is never stored as a quote.
- Promise pairings are curated data with written reasoning, reviewed before they publish.
- Polls are stored with pollster, dates, sample, question wording and link.
- Cutoffs are labeled per data family wherever a figure appears.

## Hosting and architecture

The site stays free to host on v2's stack: Astro and TypeScript, pre-rendered at build time, with React islands only where a page earns them, deployed to Cloudflare Pages on every push to master.

- **Exported JSON is the contract.** The pipeline computes every figure, score input and forecast ahead of time and writes JSON to `docs/`. Zod schemas in `site/src/lib/schemas.ts` validate it at build time, so a renamed field fails the build. The browser only filters, sorts and applies the visitor's own ratings.
- **React islands** carry the visualizations: the funding story's transforming dots, the explorable chamber, the bill swipe and the donor web. Everything else stays plain Astro, as the roster already does.
- **Pages per member and race** are pre-rendered by Astro. This answers VISION.md's "pages per thing" wall, which the Astro move already accepted.
- **Votes are big.** Roll-call positions run to hundreds of thousands per Congress (VISION.md's second wall). Pre-render per member and per bill, and load per-page JSON on demand, rather than one big fetch.
- **Browser storage:** bill ratings and zip code live in local storage. Clearing the browser clears them.
- **Large source files:** the biggest FEC files live only on the build machine today. The donor web and clusters need them in every build, so they need a durable home, such as pinned release assets or object storage.
- **Checks:** ruff, mypy, pytest, the byte-identical exporter rerun, astro check, vitest and the Playwright smoke tests run on every push to master; a PR runs only the checks for the parts it touches. New pages add smoke tests on a phone viewport.

### Needs a server or AI (flagged)

These features do not fit free static hosting as designed. Each ships in a static fallback first.

| Feature | Why it needs more | Static fallback | Server path in MIGRATION.md |
| --- | --- | --- | --- |
| Ask box, open-ended questions | Free-text questions need an AI service or query server | Fixed sample questions with precomputed answers | Built: Pages Functions at `/api` over D1, with Workers AI (ARCHITECTURE.md, Ask box) |
| Visitor reactions tally | Adding up many visitors' ratings needs a shared store | Decided tab shows polls only, visitor column hidden | A Pages Function writing to D1 or R2 |
| Accounts and saved ratings across devices | Needs auth and a database | Browser storage | Out of scope in VISION.md for now |
| Flag a pairing | Collecting reports needs somewhere to land | Link opens a prefilled GitHub issue | Not needed |

MIGRATION.md already names the server path: Neon Postgres loaded from the same pins, and Cloudflare Workers for the first feature that needs a server. Vercel is avoided because its free tier bars commercial use.

## Features Claude proposed

Craig set the vision and made every call above. These pieces started as Claude's suggestions. The first group he reviewed and kept; the second group was added while writing this spec and has not been reviewed.

### Reviewed and kept

| Feature | Where |
| --- | --- |
| Five bills before a score | Verdict flow |
| Skip button on each bill | Verdict flow |
| "How we know what funders wanted" proof from lobbying disclosures | Evidence screen |
| Sorting bloc members by money, and the "Who funds them" and "How they vote" links | Bloc sheet |
| Challenger match as a count, not a percent; "No stance found" kept visible | Challengers |
| Flag a pairing, landing as a GitHub issue | Promises |
| Top donors only in the donor web | Donors tab |
| Upcoming as a tab, later renamed Bills with Upcoming and Decided inside | Explore |
| Dotted outlines for forecasts | Visual language |

### Not yet reviewed

| Feature | Where |
| --- | --- |
| Link to the forecast track record | Forecasts |
| Tapping a bloc name lights up only its seats | Story step 10 |
| Democrats seated first within each bloc wedge | Story step 10 |
| Members table starting columns | Members tab |
| Tapping a member's name anywhere opens their record | Site-wide |
| Zip spanning several districts asks the visitor to pick; senators shown too | Verdict flow |
| No score when every bill is skipped; note when a saved bill's status changes | Verdict states |
| Loading, empty and no-match states | All screens |
| Ask box falls back to precomputed sample questions | Explore |
| "Who funds them" opens Donors filtered to the bloc; donor search centers the web | Explore |
| Qualifying-bill rule and polls-only default for the voters vs funders tally | Scoring |
| Anti-democracy box leaves the match percent unchanged | Scoring |
| Ladder rungs mapped to v2's pills and tier presets | Scoring |
| Forecast inputs (funders' lobbying plus past votes) | Scoring |
| Lobbying positions count only when the disclosure states one | Data rules |
| Per-page JSON loaded on demand; a durable home for the largest source files | Hosting |

## Build path: adapt receipts-v2 or rebuild

Recommendation: adapt receipts-v2, don't rebuild. Its data layer and stack already fit the spec. What's missing is new data (votes, lobbying, polls, promises), which either path has to build from scratch.

### How receipts-v2 fits

| Spec needs | receipts-v2 today | Fit |
| --- | --- | --- |
| Filings as truth, exact cents, unblended money | Pinned bulk files, integer cents, separate money columns | Fits |
| Free static hosting, rich visualizations | Astro with React islands on Cloudflare Pages | Fits |
| A server path for the ask box and visitor tally | Workers and Neon named in MIGRATION.md | Fits |
| More offices, challengers | Election level and jurisdiction; every candidacy | Fits |
| Members, votes, bills | Person, Member, RollCall, Vote, Bill designed, not built | Build |
| Lobbying, polls, statements, promises, blocs, clusters | None | Build (either path) |
| Donor web and clusters | Contributions pinned but held on the build machine | Change: durable storage, per-donor export |
| Two front doors | Receipt front page | Change: home page |
| Money ladder | Pills built; tier presets unblocked | Build tiers |

### Cost and risk

- **Adapt:** the cost is new readers, exporters and islands, one layer at a time. The main risk is pace: VISION.md finishes layer 1 (zero unexplained differences from v1) before layer 2 starts, so the verdict waits on votes.
- **Rebuild:** the cost is redoing pins, readers, the matcher, exporters, checks, the v1 comparison and the site, just to get back to today. The risk is the one VISION.md was written to stop: another layer of machinery, and verified figures lost. Nothing in the spec conflicts with v2's architecture, so a rebuild buys no structural gain.

### Suggested order

1. Finish layer 1, then add tier presets, bloc definitions and a per-donor export. This unlocks story steps 4 to 8 and the Members and Donors tabs.
2. Build the Person crosswalk and Member, then votes, bills and lobbying positions. This unlocks steps 1 to 3 and 9 to 10, the Bills tab and the evidence screen.
3. Add challengers from outcomes, then polls, statements and promises. This unlocks the verdict door.

## Open questions

1. Does the funding story replace the receipt front page, or do they share the home page?
2. Which roll calls count as votes against democracy, and who curates and publishes that list?
3. Does the anti-democracy box lower the match percent, or only stand beside it?
4. Does the per-member voters vs funders tally use polls only, or visitor ratings too once a server exists?
5. Which bills go on the rating cards, how are they chosen, and how often do they change?
6. How are the crypto, defense, pharma and "mostly individual" blocs defined?
7. What clustering method finds the step 7 clusters, and how is it explained to a casual voter?
8. Do the money ladder rungs map to v2's pills and tiers as proposed?
9. What dot scale do the chamber charts use on a phone: one dot per seat, or one per several?
10. What exact wording labels the anti-democracy box as a fixed rule?
11. Which forecast method ships first?
12. Does the funding story ship in stages as layers land (steps 1 to 8 need layer 1 plus members; steps 9 and 10 need votes), or wait until it can ship whole?
13. Explore later (Craig, Dec 7): Democracy Engine, a conduit the FEC lists as a corporate PAC, passed on $13.0M of earmarks in 2022 and $8.1M in 2024. The Clean rule counts that money as its donors' and not against the member. Some of those donors are PACs, which the conduit's rows name only by name, so telling corporate PACs from the rest needs a name match first. Should earmarks from corporate PACs through a conduit count against Clean?
