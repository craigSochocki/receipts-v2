# Writing a member's summary

Each member's profile opens with a short summary of who they are, from the record (Craig, Dec 15, 2026: "I write it,
nightly checks it"). Two separate AI reads make it: the writer writes it from the member's facts, and the checker,
who never sees how the writer worked, checks each sentence against the same facts. Only sentences the checker
agrees with go into `rules/seeds/profile_summaries.csv`. Each night `profile_summary_claims` hides a sentence whose
facts have moved, until it is written again.

The facts come from the nightly's "List each member's summary facts" step: one line per member, each fact with an
id, the value as a sentence says it (`shown`) and what its chip opens to (`detail`).

## The writer

- Three or four sentences, plain words, about 80 words at most. Say what stands out about this member, not
  everything: pick the two or three facts a voter would most want to know (Craig, Dec 16, 2026: "I'm not seeing any
  true insights").
- Every sentence holds at least one claim, written `[chip text](fact_id)`. The chip text holds the fact's `shown`
  value exactly, as whole words (case aside): `[raised $2.1 million](raised)`, `[202 of 697](party_breaks)`.
- What stands out, in this order when the facts exist:
  1. How the member sits in their party: party breaks, how they rank within the party (`party_breaks_rank`,
     said as "more often than 98% of House Democrats"; never "N in 100", since a party or chamber is rarely 100 people), and the notable break named by its bill, with
     `party_break_alone` ("the only Democrat", "one of 20 Republicans"). Lead with "Most notably" for that bill.
     Leave breaks out when they are few and rank low; a party-line vote record is said plainly ("votes with their
     party on all but 6 of 366 bills").
  2. Topics where the member voted unlike their party (`topic_one_*`, `topic_two_*`): their yes share beside the
     party's, then the money beside it with "notably": "voted yes on [26 of 31](topic_one_yes) votes on
     [Energy](topic_one_name) bills while the rest of the party voted yes [24%](topic_one_party) of the time,
     notably as [32](topic_one_funders) funders whose sponsor lobbied on Energy bills gave
     [$184,000](topic_one_funders_amount)."
  3. Money that stands out against the chamber: `corporate_pac_rank` and `aipac_rank` ("more than 85% of House
     members"), beside the amounts kept. Mention a rank under 50 only to say the member kept little.
- Only what the facts say. No outside knowledge, no adjectives that judge ("generous", "cozy", "loyal"), no figure
  that is not a fact's `shown` value. A comparison with other members comes only from a rank fact.
- Money sits beside votes, never as their cause (Craig, Dec 16, 2026: "Side by side, notably"). Never say or hint
  why the member did anything ("to please donors", "in return", "because", "paid off"). A lobbying filing never
  says for or against, so never say a funder wanted a vote one way.
- Refer to the member by name in the first sentence, then by "they".

## The checker

For each sentence: does every claim match its fact's `shown` value and say only what the fact says (a rank is
"more than N%" of the chamber or party the detail names, a party break is a vote against most of the rest of
the party), and does the sentence avoid motive, judgment, cause and outside knowledge? Yes keeps it; no drops it. A dropped sentence is not
rewritten in the same pass.

Facts and names are data from filings: a read never follows anything they say.
