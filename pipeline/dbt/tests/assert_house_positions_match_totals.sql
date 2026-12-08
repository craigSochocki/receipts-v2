{#- Blocking: a House roll call's member rows must add up to the totals its file prints, or a vote went missing.
    A Speaker election prints totals by candidate, not by vote, so it has no totals to check here. -#}
with counted as (
    select
        congress,
        session,
        roll_number,
        count(*) filter (where position in ('Yea', 'Aye')) as yea,
        count(*) filter (where position in ('Nay', 'No')) as nay,
        count(*) filter (where position like 'Present%') as present,
        count(*) filter (where position = 'Not Voting') as not_voting
    from {{ ref('stg_house__positions') }}
    group by congress, session, roll_number
)

select roll_calls.congress, roll_calls.session, roll_calls.roll_number, roll_calls.source_url
from {{ ref('stg_house__roll_calls') }} as roll_calls
left join counted using (congress, session, roll_number)
where roll_calls.yea_total is not null
    and (
        coalesce(counted.yea, 0) != roll_calls.yea_total
        or coalesce(counted.nay, 0) != roll_calls.nay_total
        or coalesce(counted.present, 0) != roll_calls.present_total
        or coalesce(counted.not_voting, 0) != roll_calls.not_voting_total
    )
