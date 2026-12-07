# Bloc rules

A bloc rule says which donors belong to a bloc, in a form anyone can read and check. Each rule is one SQL file in `models/blocs/`, returning `donor_committee_id`, `bloc` and `rule`: the rule in plain words, shown on screen beside every match it makes. Lists a rule reads, such as tracked committee IDs or FEC code lists, live in `seeds/` as CSV files, and the Python pipeline reads the same files, so each constant is written once.

To add a rule, write its SQL file and add its name to `macros/bloc_rules.sql`; a test fails if a rule file is missing from that list. A donor may sit in two blocs only when the pair is listed in `seeds/bloc_overlaps_allowed.csv`, with the reason, who approved it and when; otherwise the nightly build fails and nothing publishes.

To dispute a match, open an issue naming the donor, the bloc and the rule shown beside it. A fix changes the rule or its seed in a pull request, so every change to who counts as what is public and dated.

## Seats

`seeds/house_seats.csv` and `seeds/senate_classes.csv` are the seat grid for the 119th and 120th Congresses: House seats per state after the 2020 census (435) and each state's two Senate classes, read from the congress-legislators roster on December 7, 2026. Delegates have no seat here. `seeds/party_names.csv` spells out FEC's party codes for winners who aren't on the roster yet. If the roster ever seats a member outside this grid, the nightly build fails and nothing publishes.
