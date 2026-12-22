-- Every House and Senate roll call, with the swipe rule's kind (rules/models/votes/roll_call_kinds.sql), the
-- bill it was on and, for a vote on an amendment, the amendment's key in amendments. The Senate's absent
-- count is its not-voting count.
with both_chambers as (
    select
        chamber, congress, session, roll_number, vote_date, question, result,
        legis_num as document, description as title, amendment_number,
        yea_total, nay_total, present_total, not_voting_total, source_url
    from {{ ref('stg_house__roll_calls') }}
    union all
    select
        chamber, congress, session, roll_number, vote_date, question, result,
        document_name, title, amendment_number,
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
    kinds.roll_call_kind,
    kinds.bill_key,
    case
        when kinds.swipe_kind = 'amendment' and nullif(roll_calls.amendment_number, '') is not null
        then roll_calls.congress::varchar || '-' || lower(roll_calls.chamber) || '-'
            || regexp_extract(roll_calls.amendment_number, '([0-9]+)$', 1)
    end as amendment_key,
    roll_calls.document,
    roll_calls.title,
    cast(roll_calls.yea_total as bigint) as yea,
    cast(roll_calls.nay_total as bigint) as nay,
    cast(roll_calls.present_total as bigint) as present,
    cast(roll_calls.not_voting_total as bigint) as not_voting,
    roll_calls.source_url
from both_chambers as roll_calls
left join {{ ref('roll_call_kinds') }} as kinds using (chamber, congress, session, roll_number)
