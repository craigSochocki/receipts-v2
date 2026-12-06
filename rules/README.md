# Bloc rules

A bloc rule says which donors belong to a bloc, in a form anyone can read and check. Each rule is one SQL file in `models/blocs/`, returning `donor_committee_id`, `bloc` and `rule`: the rule in plain words, shown on screen beside every match it makes. Lists a rule reads, such as tracked committee IDs or FEC code lists, live in `seeds/` as CSV files, and the Python pipeline reads the same files, so each constant is written once.

To add a rule, write its SQL file and add its name to `macros/bloc_rules.sql`; a test fails if a rule file is missing from that list. A donor may sit in two blocs only when the pair is listed in `seeds/bloc_overlaps_allowed.csv`, with the reason, who approved it and when; otherwise the nightly build fails and nothing publishes.

To dispute a match, open an issue naming the donor, the bloc and the rule shown beside it. A fix changes the rule or its seed in a pull request, so every change to who counts as what is public and dated.
