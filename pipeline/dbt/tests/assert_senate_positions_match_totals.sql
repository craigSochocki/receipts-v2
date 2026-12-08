{#- Blocking: a Senate roll call's senator rows must add up to the counts its file prints, or a vote went missing.
    The Senate counts absent senators as not voting. A Vice President who breaks a tie is not a senator, so that
    one vote may sit in the count without a row. Guilty and Not Guilty are an impeachment trial's yea and nay.
    A senator "Present, Giving Live Pair" is counted present. A motion carried with no tally, like a motion to open
    the doors after a closed session (116th, 2nd session, vote 216), lists every senator as Not Voting and prints
    no absent count, so a roll call with no one voting is let through. -#}
with counted as (
    select
        congress,
        session,
        roll_number,
        count(*) filter (where position in ('Yea', 'Guilty')) as yea,
        count(*) filter (where position in ('Nay', 'Not Guilty')) as nay,
        count(*) filter (where position like 'Present%') as present,
        count(*) filter (where position = 'Not Voting') as not_voting
    from {{ ref('stg_senate__positions') }}
    group by congress, session, roll_number
),

compared as (
    select
        roll_calls.*,
        coalesce(counted.yea, 0) + (roll_calls.tie_breaker_vote = 'Yea')::int as yea_with_tie,
        coalesce(counted.nay, 0) + (roll_calls.tie_breaker_vote = 'Nay')::int as nay_with_tie,
        coalesce(counted.yea, 0) as yea,
        coalesce(counted.nay, 0) as nay,
        coalesce(counted.present, 0) as present,
        coalesce(counted.not_voting, 0) as not_voting
    from {{ ref('stg_senate__roll_calls') }} as roll_calls
    left join counted using (congress, session, roll_number)
)

select congress, session, roll_number, source_url
from compared
where yea_total not in (yea, coalesce(yea_with_tie, yea))
    or nay_total not in (nay, coalesce(nay_with_tie, nay))
    or present_total != present
    or (not_voting_total != not_voting and not (not_voting_total = 0 and yea + nay + present = 0))
