# Challenger Stances and Polls Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three parts of the verdict that have no data yet get it. Challengers get stated positions on the bills a visitor rated, each sourced and drawn dashed, so the challenger ledger compares them with the incumbent bill by bill. Polls give "Who got their way?" and the verdict's "when voters and funders disagreed" line their voters' side, cited and labeled apart from visitor reactions. Funders' own published letters give it the funders' side.

**Status:** Draft. The open choices below are being decided with Craig one at a time; tasks are filled in once they are.

**Spec:** [SPEC.md](../../SPEC.md) (Challengers, Voters vs funders, Scoring rules, Data rules), the [votes plan](2026-12-07-votes.md) and the [Congress turnover plan](2026-12-07-congress-turnover.md).

## Decided before this plan

Craig's, Dec 6 unless dated.

- **Challengers:** one ledger, two columns, bill by bill; stated positions in dashed boxes, each linked to where it was said, plus top funder and exact amount; a challenger's match is a count ("3 of 4 stated positions match you"), never a percent; a bill with no known position shows "No stance found", never hidden.
- **Voters vs funders:** cited polls and visitor reactions, always labeled apart; "Who got their way?" split bar on decided bills where voters and funders wanted opposite things; the verdict shows "When voters and funders disagreed: Funders X, Voters Y".
- **Visual language:** solid = vote, dashed = statement, dotted = forecast.
- **Statements are stored as filed:** person, source, date, exact text, URL; a paraphrase is never stored as a quote (SPEC.md data rules). Polls are stored with pollster, dates, sample, question wording and link.
- **Review:** judgment calls go through Craig's blind queue (name and party hidden), each call public and disputable, a second reviewer once volunteers exist (promises, Dec 6; reused for the anti-democracy list, votes plan choice 11).
- **Visitor tally:** ratings never leave the phone; a shared visitor tally comes later, opt-in.
- **Votes plan (Dec 7):** swipe bills from the 115th Congress on, current and previous Congress first; a funder is a lobbying client whose PAC backed the member or spent for them or against their strongest opponent.
- **Hard line:** never tune verdicts toward far-right authoritarian ends.

## What I checked (Dec 7, on each publisher's own pages)

- **Lobbying filings never say for or against** (votes plan). So "Who got their way?" needs a funder's position from somewhere else as well as a poll. Polls alone light up nothing.
- **Funders do publish positions themselves.** Groups send Congress signed "key vote" letters naming a bill and saying support or oppose; the U.S. Chamber of Commerce keeps every one on its "Letters to Congress" page. These are the funder's own words with a date and a link, which fits "a position counts only when the disclosure states it".
- **MapLight's bill-positions dataset has ended.** It covers 2007 to 2021 (225,000 positions on 14,000 bills), is no longer updated, and is offered for research use for a licensing fee.
- **The Cooperative Election Study (CES) asks about real roll calls.** Each year its 50,000-plus respondents are asked "If you were in Congress would you have voted FOR or AGAINST each of the following?" on a handful of actual votes (2018: Gorsuch, Kavanaugh, two sanctions bills). Responses are public on Harvard Dataverse through CES 2025, each respondent with state and district. The items include nominations, so only the bill items can match a swipe card.
- **Candidate questionnaires are thin and mostly closed.** Vote Smart's Political Courage Test data is free through its API, but answers are by issue, not bill, and many candidates skip it. Ballotpedia's Candidate Connection answers are sold as a paid data product.
- **AAPOR's Transparency Initiative** lists pollsters that agree to publish their methods, wording and sample, which gives a published bar for "which polls count".

## Open choices

My pick is marked on each; Craig decides.

1. **Decided Dec 7 (Craig picked "Yes, from funders' own letters" on the card): funder positions join this plan.** A funder's position on a bill comes from its own published words: signed key-vote letters and letters to Congress, and testimony, each saved with date, exact text and link. An AI finds them and proposes the bill and side; Craig reviews each in the blind queue; each call is public and disputable. This gives "Who got their way?", the verdict's voters vs funders line and the "sided with funders" reason their funder side. Not chosen: its own step later; licensing MapLight's archive (ends 2021). Scope addition was mine.
2. **Decided Dec 7 (Craig picked "Every FEC filer" on the card): which challengers.** Every candidate who has filed with the FEC for the seat, primary and general, even with nothing raised. The list comes from the FEC candidate master the pipeline already reads. Challengers are listed by money raised, most first, with "$0 raised" shown as a dash per the empty-state rule (my call, so a long field stays readable). A candidate who has withdrawn or lost the primary drops off once the FEC or the official result shows it. Not chosen: money raisers, then the ballot (my pick); general-election nominees only.
3. **Decided Dec 7 (Craig: "A for now, we can mock up a C option in the future work"): where challenger stances come from.** The candidate's own public words: campaign site, press releases, debates, social posts. An AI finds them; each is stored as filed (person, source, date, exact text, URL) with a saved copy and its SHA-256 in R2 plus an Internet Archive link, so the proof survives a deleted page. Not chosen: third-party questionnaires only (Vote Smart answers by issue; Ballotpedia's are paid). Future work: a survey we send every candidate on the swipe bills (my invention), to be mocked up later.
4. **Decided Dec 7 (Craig picked "Names the bill or takes a side on what it does" on the card): when a statement, poll question or funder letter counts for a bill.** When it names the bill (number or exact title) or takes a clear side on what the bill does. An AI proposes each match with its reasoning; Craig reviews blind; each shows "named the bill" or "on what the bill does", is public and disputable. Issue-level stances ("I'll fight big pharma") never count. Promises keep their own stricter rule (Dec 6). Not chosen: named bill only; issue-level stances.
5. **Decided Dec 7 (Craig: "We should count the updated stance then as a candidate, and perhaps note how the stance shifted. If in primary they said money out of politics but then into general said 'nvm about that' we should call it out that they flip flopped after the secured the nom. It's kind of a betrayal to primary voters"): changed statements.** The newest statement counts. Older ones stay listed under it, marked "changed", with both dates, so the shift is on the record. When the change comes after the candidate won the primary (the official result date), the row is called out as "Changed after winning the primary", with the primary-season statement and the general-season one side by side. The label wording is mine and states only the dates and both quotes. Not chosen: showing "mixed" and counting neither; the first statement counting.
6. **Decided Dec 7 (Craig picked "CES plus pollsters in AAPOR's Transparency Initiative" on the card): which polls count.** CES items that ask about a real roll call, plus polls from AAPOR Transparency Initiative members that publish full question wording, field dates and sample. Each counted poll is listed in a poll registry seed with its pollster, dates, sample size, population and a saved copy of its release. Not chosen: Transparency Initiative members only; any poll that publishes wording, dates and sample.
7. **Decided Dec 7 (Craig picked "Every counted poll shows a majority" on the card): when voters' side is clear.** Voters' side on a bill is clear only when every counted poll fielded between the bill's introduction and its vote shows a majority of all respondents, unsure included, on the same side. One counted poll is enough if it is the only one. Otherwise the bill shows "Voters split" or "No poll found" and leaves the voters vs funders tally (my labels). Not chosen: the average of counted polls over 50% among those with an opinion; the latest poll's larger side.
8. **Decided Dec 7 (Craig asked "Is there a way to somehow include all 3?", then picked "Show all three, nationwide decides" on the card): whose voters.** Each bill shows three voters lines. Nationwide is solid and is the only line that feeds the tally, so every member is judged against the same voters. The member's state is solid, shown and not counted, where CES has at least 400 respondents in that state (the 400 is my number). The district is a modeled estimate, drawn dotted, shown and not counted. Not chosen: the most local reliable line decides; nationwide only.
9. **Decided Dec 7 (Craig picked "Polls only" on the card): visitor reactions.** The verdict's voters vs funders tally uses polls only. Visitor reactions show on the Decided tab, labeled "Visitors here" apart from polls, once the opt-in visitor tally from the architecture plan exists; they never feed the tally. Not chosen: both counting, as two lines; building the opt-in visitor tally in this step.
10. **Decided Dec 7 (Craig picked "Polls and funder letters right after votes" on the card): build order.** Polls and funder positions are their own step right after votes, since they finish the verdict's voters vs funders line. Challenger stances join step 5 with promises, since both use the saved-statement table, the stance finder and the blind review queue. The order becomes: new Congress > votes > polls and funders > 4 live layer > 5 promises, challengers and forecasts. Not chosen: all of it after step 4; all of it as one step right after votes.
11. **What ships.** A (my pick): hidden pages for "Who got their way?" and a race's challenger ledger, plus the review queue. B: data files only. C: "Who got their way?" only.

## Global Constraints

- Everything earlier steps require still holds: integer cents, `null` never `0`, a source ID on every row, create-once publishing, pinned files feed the dataset and APIs only audit.
- A statement row keeps person, source, date, exact text, URL, a saved copy's SHA-256 and an archive link. A poll row keeps pollster, field dates, population, sample size, exact question wording, response shares and link.
- No URL is guessed (AGENTS.md).
- Every match of a statement, poll or funder position to a bill shows the rule or the reasoning behind it, and is disputable.
- Pipeline PRs dry-run Pipeline (nightly) on the branch with real data before Craig is asked to merge (Dec 7).
- One change per commit; docs move with the code; US spelling; no em-dashes.

## Tasks

Written once the open choices are decided.

## Future work

- **District voter estimates** (choice 8): a published model from CES responses, drawn dotted, with its method and error shown. Built after the nationwide and state lines ship.
- **Our own candidate survey** (choice 3, Craig: mock it up later). Every candidate gets the swipe bills to answer For or Against; answers show dashed, sourced to the survey.

## Open risks

- **Few bills qualify.** A bill needs a poll and a funder's stated position on opposite sides. Most will have neither; the tally says how many bills it rests on.
- **Poll wording leans.** Two polls on one bill can disagree because of wording; the exact wording always shows beside the figure.
- **Campaign sites change and vanish.** Only the saved copy and the archive link prove what was said.
