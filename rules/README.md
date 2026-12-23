# Bloc rules

A bloc rule says which donors belong to a bloc, in a form anyone can read and check. Each rule is one SQL file in `models/blocs/`, returning `donor_committee_id`, `bloc` and `rule`: the rule in plain words, shown on screen beside every match it makes. Lists a rule reads, such as tracked committee IDs or FEC code lists, live in `seeds/` as CSV files, and the Python pipeline reads the same files, so each constant is written once.

To add a rule, write its SQL file and add its name to `macros/bloc_rules.sql`; a test fails if a rule file is missing from that list. A donor may sit in two blocs only when the pair is listed in `seeds/bloc_overlaps_allowed.csv`, with the reason, who approved it and when; otherwise the nightly build fails and nothing publishes.

To dispute a match, open an issue naming the donor, the bloc and the rule shown beside it. A fix changes the rule or its seed in a pull request, so every change to who counts as what is public and dated.

## Seats

`seeds/house_seats.csv` and `seeds/senate_classes.csv` are the seat grid for the 119th and 120th Congresses: House seats per state after the 2020 census (435) and each state's two Senate classes, read from the congress-legislators roster on December 7, 2026. Delegates have no seat here. `seeds/party_names.csv` spells out FEC's party codes for winners who aren't on the roster yet. If the roster ever seats a member outside this grid, the nightly build fails and nothing publishes.

`seeds/members_never_sworn.csv` lists members-elect who appear on a roll call but never took office, so congress-legislators has no entry for them, each with the reason. A listed member may only appear as Not Voting; any other vote from an ID missing from congress-legislators still fails the nightly build.

## Lobbying

`models/lobbying/bill_mentions.sql` finds which lobbying filings name which bills (votes plan choice 7: bill numbers plus exact short titles). Each filing is read in the Congress its year falls in. A **number** match is a printed bill number in an activity's description ("H.R. 1234", "H. R. 1234", "HR1234", "S. 56", "H.J.Res. 7"); a bare S counts only when capital and not after a dot or a letter, so "U.S. 2025" is no bill, and a list ("H.R. 1 and 2") gives only its first number. A **short_title** match is a bill's exact short title, up to case and punctuation, as whole words, three words at least. Every row carries the rule that made it. Only bills the vote record holds are kept. Overrides for a wrong or missed match are not built yet.

`models/lobbying/client_funders.sql` says which lobbying clients are funders (choice 8): a client whose name is the connected organization FEC records for a PAC that gave to a candidate or spent outside money, matched up to case and punctuation only. A client with rows in `seeds/lobbying_client_overrides.csv` (client, committee, reason, who approved it, when) uses only those rows. The PAC test counts any contribution to a candidate and any independent expenditure; it does not yet ask whether the money went for a member or against their strongest opponent. `models/lobbying/bill_lobbying.sql` joins the two: one row per bill and funder, with the filings behind it. It says a funder lobbied on a bill, never for or against.

## The swipe bills

`models/votes/swipe_bills.sql` ranks the cards a visitor swipes (votes plan choices 2 to 6): the same list for everyone, five to start and then as many more as the visitor wants. A card is a bill with a counted final vote (passage, concurring in an amendment, adopting a conference report, overriding a veto), or one vote on agreeing to an amendment, which is its own card. It qualifies when a funder lobbied on the bill (`bill_lobbying`) and its vote is in the sitting Congress or the one before. Ranked first to last: bills with a counted final vote in both chambers; then the closest margin (a bill's margin is its closer chamber's, yeas minus nays over yeas plus nays, from that chamber's newest counted final vote); then the later vote date; then the card key. Each row carries a plain-words reason ("House voted 300 to 100 and Senate voted 51 to 49; 1 funder lobbied on it"). Filings say a funder lobbied on a bill, never for or against, and the reason says no more. An amendment vote whose bill the file does not name stays out until the Senate's `amendment_to_document_number` is staged.

## Clean marks

`models/clean/clean_marks.sql` is Craig's clean rule, decided December 7, 2026. Every member and winner in the 119th and 120th Congresses gets two marks: **Clean** reads their current term, from the election that won it (a class 3 senator elected in 2022 is judged on 2021 to 2026), and **Career Clean** reads every FEC cycle on file. The rule's plain words travel with every mark:

- Any dollar kept from a corporate PAC or from AIPAC breaks the mark, AIPAC's earmarks included. Corporate PACs are read from `seeds/corporate_pac_codes.csv` and AIPAC and UDP from `seeds/named_committees.csv`, the same lists the bloc rules read.
- Money for every office counts, not only the seat held: a House member's corporate PAC money for a Senate or presidential run breaks their marks too (Craig, December 7, 2026).
- A gift the member's committee refunded in full (FEC's 22Z, or the PAC's own negative entry) is excused; a partial refund leaves the kept part, which still breaks it. Refunds are matched donor by donor, and a donor's refunds pay back its oldest gifts first, so a refund of a gift from before the term doesn't excuse a gift kept during it. Both the gift and the refund show on the ledger. When both sides file the same refund, it counts once, and a filed row counts once even when its committee is tied to two of the member's FEC IDs.
- Outside spending for the member, or against their strongest opponent (the other candidate with the most votes in the race), breaks it, unless a party committee spent it. Party committees are the FEC types in `seeds/party_committee_types.csv`; their spending is shown and never counts. Only this cycle's general election results are loaded, so spending against an opponent is credited for 2026 general races only.
- Earmarks a conduit such as Democracy Engine passed on are the donors' money, not the conduit's, and don't count against it.
- A member with no money on file in the window gets `no_money`, shown as a dash.

`reasons` lists which kinds broke a mark: `corporate_pac`, `aipac`, `udp`, `outside_for` and `outside_against_opponent`.

## Window totals

`models/clean/window_totals.sql` says what each member raised inside each mark's window, so the funding factor (VERDICT.md, build step 2) divides by a total covering the same cycles as the mark it sits beside (Craig, Dec 21, 2026: "Match the window"). The money comes from the campaigns' own summary reports (weball for closed cycles, webl for the current one), under every FEC candidate ID the member has run under, and "raised" is the career-money definition: individual contributions (the summaries carry no itemized split), plus other-committee and party-committee contributions; the candidate's own money, loans and transfers are not in it. Every window gets a row, zeros when no summary in the window reports any of it.

## The funding factor

`models/factors/funding.sql` is generated from `rrl/funding.rrl` by the RRL compiler (`python -m rrl generate`), never edited by hand: 100 minus the share of the money raised in each mark's window that came from corporate PACs, AIPAC or UDP spending for the member, over the `window_totals` beside the same mark. A member whose mark is `no_money` has no funding row; a window with dirty money but nothing raised scores 0 (`udp_only`); a window with neither scores null (`no_countable_money`). The golden diff — the generated model against a hand computation from `clean_marks` and `window_totals` — runs in `pipeline/tests/test_rrl_pilot.py`. The `.rrl` files are the source of truth for the verdict (cutover, Dec 23, 2026): change the rule and regenerate. The generated tests for the model live in `rrl/generated/`, beside the rules: dbt reads every `.py` under `models/` as a Python model, so they cannot sit beside the model they test.

## The blind review queue

Some matches need a person's judgment: which bill a funder's letter, a poll question or a candidate's statement is about, and which side it takes. An AI finder proposes each one as a row in `seeds/review_proposals.csv`, by pull request: the exact text, its source and date, the bill, the proposed side, whether it named the bill or took a side on what the bill does, and its reasoning. A statement also carries `statement_kind`, promise or stated position, read as `reads/statements.md` says; the queue page doesn't show it, and a call doesn't depend on it. Nothing it proposes reaches a screen until Craig approves it (challengers and polls plan, Task 1).

The queue page shows each waiting proposal blind. `macros/review.sql` replaces every name in the proposal's `redact` list with "[the speaker]", drops party-state tags such as "(R-TX)", turns party words into "[party]", and hides the source link whenever a person was hidden, since a campaign site's address names its candidate. A funder keeps its name: funders have no party.

Craig makes each call on the locked review page (`/receipts/review`, behind Cloudflare Access), which saves it to D1; before the nightly, the review-calls workflow copies saved calls into `seeds/review_decisions.csv`: the item, the bill, side and match type it was made on, `approved` or `rejected`, the optional reason and the date. Not every proposal waits for a call: `models/review/review_routing.sql` sends low-confidence proposals to the queue and only a random spot check of the confident ones (promises naming no bill that two AI reads agreed on), holding the rest until the spot check passes. `models/review/reviewed_matches.sql` publishes approved calls with their reasons, and the confident matches that skipped review labeled "two AI reads agreed"; rejected calls stay in the seed and never publish. A call holds only while the proposal still proposes the same bill, side and match type; if a finder changes any of them, the item waits in the queue again. Every call is public and disputable: open an issue naming the item and the reason shown beside it.
