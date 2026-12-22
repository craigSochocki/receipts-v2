# How the records link

One map of what The Receipts keeps and how each kind of record links to the others. Every link names
the key it joins on and where that key comes from, so any figure on screen can be walked back to a
filing. Tables are the published ones (`pipeline/dbt/models/published`) and the rule models
(`rules/models`). Planned links are marked **planned**.

```mermaid
erDiagram
    MEMBER ||--o{ CANDIDATE : "bioguide_id to candidate_id (roster)"
    MEMBER ||--o{ SEAT : "bioguide_id"
    CANDIDATE ||--o{ COMMITTEE : "candidate_id"
    COMMITTEE ||--o{ CONTRIBUTION : "committee_id"
    DONOR_COMMITTEE ||--o{ CONTRIBUTION : "donor_committee_id"
    DONOR_COMMITTEE }o--o{ BLOC : "bloc rule"
    DONOR_COMMITTEE ||--o{ OUTSIDE_SPENDING : "spender_committee_id"
    CANDIDATE ||--o{ OUTSIDE_SPENDING : "candidate_id + stance"
    CANDIDATE ||--o{ RACE_RESULT : "candidate_id (matched)"
    MEMBER ||--o{ VOTE : "bioguide_id"
    ROLL_CALL ||--o{ VOTE : "chamber, congress, session, roll_number"
    BILL ||--o{ ROLL_CALL : "bill_key"
    BILL ||--o{ AMENDMENT : "bill_key"
    DONOR_COMMITTEE ||--o{ LOBBYING : "committee_id via client"
    BILL ||--o{ LOBBYING : "bill_key"
    CANDIDATE ||--o{ CAMPAIGN_SITE : "candidate_id + campaign_year"
    CAMPAIGN_SITE ||--o{ STATEMENT : "planned"
    STATEMENT ||--o{ PROMISE : "planned"
    PROMISE }o--o| BILL : "bill_key + side (planned)"
```

## The kinds of record

| Record | Table | Key | Source ID kept |
|---|---|---|---|
| Member (a person in Congress) | `seats`, `votes` | `bioguide_id` | congress-legislators roster |
| Candidate (one FEC registration) | `candidates` | `candidate_id` | FEC candidate master |
| Campaign committee | `committees` | `committee_id` | FEC linkage file |
| Contribution | `contributions` | `source_id` (FEC `SUB_ID`) | `image_number` for the filing link |
| Donor committee in a bloc | `donor_blocs`, `candidate_bloc_money` | `donor_committee_id` + `bloc` | the bloc's rule in plain words |
| Outside spending | `outside_spending` | `source_id` | `file_number`, `transaction_id`, `image_number` |
| Race result | `race_results` | `race_id` + `candidate_id` | Call the Map row, `match_route` |
| Clean mark | `member_marks` | `congress` + `candidate_id` + `mark_kind` | the money behind it, `rule` |
| Roll call | `roll_calls` | chamber, congress, session, roll number | the clerk's vote file |
| Vote | `votes` | roll call + `member_id` | `position_as_filed` |
| Procedural vote that counts in the verdict | `member_scored_procedural_votes` | roll call + `bill_key` + `bioguide_id` | the roll call's key |
| Bill | `bills`, `bill_details` | `bill_key` | GovInfo Bill Status |
| Amendment | `amendments` | `amendment_key` | the clerk's vote file |
| Lobbying on a bill | `bill_lobbying` | `bill_key` + funder | LDA `filing_uuid`s |
| Campaign site capture | `stg_wayback__campaign_captures` | candidate, year, `archive_url` | Archive capture time and digest |
| Campaign page saved from the live site | `stg_live__campaign_pages` | `candidate_id` + `asked_url` | our copy's SHA-256 and time saved |
| Campaign website as filed | `stg_fec__campaign_websites` | `candidate_id` + `committee_id` | FEC committee record |
| Statement (**planned**) | `statements` | `statement_id` | saved copy, SHA-256, Archive address |
| Promise (**planned**) | `promises` | `statement_id` + `bill_key` | the statement's exact words |

## The links, and what makes each one

- **Member to candidate:** one person can hold several FEC candidate IDs (a House run, then a Senate
  run). The congress-legislators roster lists them; money counts across all of a member's IDs.
- **Candidate to committee:** FEC's linkage file, principal (P) or authorized (A).
- **Contribution to donor and bloc:** a contribution names its donor committee by ID; a donor joins a bloc
  by a published rule (`rules/models/blocs`), shown beside every match and open to dispute.
- **Outside spending to candidate:** the spender's filing names the candidate and whether it was for or
  against.
- **Race result to candidate:** matched by name and race (`int_result_matches`); `match_route` says how.
- **Vote to member:** the clerk's ID for the member, joined to `bioguide_id` through the roster.
- **Roll call to bill:** the vote file names the bill; `swipe_kind` says which votes count.
- **Funder to bill:** a lobbying client that is a PAC's connected organization (or an override) lobbied on
  the bill. It never says for or against. A funder's side comes only from its own letters, through review.
- **Campaign site to candidate:** the website the campaign committee filed with the FEC, or the hand-kept
  list where FEC has none, for the member's last election.
- **Statement to promise to bill (planned):** a promise is a statement that names a bill or takes a side on
  what it does. Finders propose the link; review decides it (`rules/models/review`). Only approved links
  publish (`reviewed_matches`), each with its reason.

## Who makes a link

| Made by | Links | Can be disputed |
|---|---|---|
| The filing itself | contribution, outside spending, vote, roll call to bill | the filing is the record |
| A published rule | donor to bloc, clean mark, swipe kind, funder to lobbying client | yes, the rule shows beside it |
| A name match | race result to candidate | yes, `match_route` shows how |
| Review (AI proposes, Craig decides blind) | funder side, poll item, statement or promise to bill | yes, every call is public with its reason |
