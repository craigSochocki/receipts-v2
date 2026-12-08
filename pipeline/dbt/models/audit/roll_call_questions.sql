-- Every question wording the two chambers print on a roll call, with how many roll calls use it and one example.
-- The swipe rule (votes plan, choice 2) is written from these exact strings, so it is read here, never guessed.
-- House: vote-question plus the Clerk's vote-type. Senate: question plus the document type the vote was on.
with both_chambers as (
    select
        chamber, congress, question, vote_type, legis_num as document, description as example_title,
        vote_date, roll_number, session
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, question, null as vote_type, document_name, coalesce(amendment_purpose, title),
        vote_date, roll_number, session
    from {{ ref('stg_senate__roll_calls') }}
)

select
    chamber,
    question,
    vote_type,
    count(*) as roll_calls,
    min(congress) as first_congress,
    max(congress) as last_congress,
    arg_max(document, vote_date) as example_document,
    arg_max(example_title, vote_date) as example_title
from both_chambers
group by chamber, question, vote_type
order by chamber, roll_calls desc
