-- Every House and Senate roll call, with the swipe rule's kind (rules/models/votes/roll_call_kinds.sql) and the
-- bill it was on. The Senate's absent count is its not-voting count.
with both_chambers as (
    select
        chamber, congress, session, roll_number, vote_date, question, result,
        legis_num as document, description as title,
        cast(null as varchar) as amendment_number, cast(null as varchar) as amendment_purpose,
        yea_total, nay_total, present_total, not_voting_total, source_url
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, session, roll_number, vote_date, question, result,
        document_name, title, amendment_number, amendment_purpose,
        yea_total, nay_total, present_total, not_voting_total, source_url
    from {{ ref('stg_senate__roll_calls') }}
)

select
    roll_calls.chamber,
    cast(roll_calls.congress as bigint) as congress,
    cast(roll_calls.session as bigint) as session,
    cast(roll_calls.roll_number as bigint) as roll_number,
    roll_calls.vote_date,
    roll_calls.question,
    roll_calls.result,
    kinds.swipe_kind,
    kinds.bill_key,
    roll_calls.document,
    roll_calls.title,
    nullif(roll_calls.amendment_number, '') as amendment_number,
    nullif(roll_calls.amendment_purpose, '') as amendment_purpose,
    cast(roll_calls.yea_total as bigint) as yea,
    cast(roll_calls.nay_total as bigint) as nay,
    cast(roll_calls.present_total as bigint) as present,
    cast(roll_calls.not_voting_total as bigint) as not_voting,
    roll_calls.source_url
from both_chambers as roll_calls
left join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
