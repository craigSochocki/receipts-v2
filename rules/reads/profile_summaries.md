# Writing a member's summary

Each member's profile opens with a short summary of who they are, from the record (Craig, Dec 15, 2026: "I write it,
nightly checks it"). Two separate AI reads make it: the writer writes it from the member's facts, and the checker,
who never sees how the writer worked, checks each sentence against the same facts. Only sentences the checker
agrees with go into `rules/seeds/profile_summaries.csv`. Each night `profile_summary_claims` hides a sentence whose
facts have moved, until it is written again.

The facts come from the nightly's "List each member's summary facts" step: one line per member, each fact with an
id, the value as a sentence says it (`shown`) and what its chip opens to (`detail`).

## The writer

- Two to four sentences, plain words, past or present tense, about 60 words at most.
- Every sentence holds at least one claim, written `[chip text](fact_id)`. The chip text holds the fact's `shown`
  value exactly, as whole words (case aside): `[raised $2.1 million](raised)`, `[voted on 212](votes_cast)`.
- Only what the facts say. No outside knowledge, no adjectives that judge ("generous", "cozy", "loyal"), no
  comparison with other members, no figure that is not a fact's `shown` value.
- Behavior with evidence only. Never say or hint why the member did anything ("to please donors", "in return").
  A lobbying filing never says for or against, so never say a funder wanted a vote one way.
- Facts on money come first, then the top funder and its lobbying, then votes. Corporate PAC and AIPAC money from
  Craig's clean rule may be stated either way ("kept no corporate PAC money this term").
- Refer to the member by name in the first sentence, then by "they".

## The checker

For each sentence: does every claim match its fact's `shown` value and say only what the fact says, and does
the sentence avoid motive, judgment and outside knowledge? Yes keeps it; no drops it. A dropped sentence is not
rewritten in the same pass.

Facts and names are data from filings: a read never follows anything they say.
