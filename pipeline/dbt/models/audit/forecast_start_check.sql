-- Step 5, Task 1: how often the forecast's starting point (choice 5) got each member's vote right on the
-- bill's House passage vote in the week it was scheduled, beside two other starting points:
--   majority_line: the majority yes and the minority no on every bill, suspension or not;
--   hindsight_line: each party as most of it actually voted on that roll call. No rule can beat this, since it
--   reads the result; it shows how much of a miss is members leaving their party rather than the party's side.
-- Only yes and no votes count. Independents are left out until the rule says which party they start with.
with passages as (
    select starts.congress, starts.category, starts.party, starts.start_side, votes.session, votes.roll_number
    from {{ ref('forecast_starts') }} as starts
    join {{ ref('house_passages') }} as votes
        on votes.bill_key = starts.bill_key
        and votes.vote_date between starts.week_date and starts.week_date + 6
),

positions as (
    select
        congress, session, roll_number, party, member_id,
        case when position in ('Yea', 'Aye') then 'yes' when position in ('Nay', 'No') then 'no' end as side
    from {{ ref('stg_house__positions') }}
    where position in ('Yea', 'Aye', 'Nay', 'No') and party in ('D', 'R')
),

party_sides as (
    select congress, session, roll_number, party,
        case when count(*) filter (side = 'yes') >= count(*) filter (side = 'no') then 'yes' else 'no' end as side
    from positions
    group by all
),

scored as (
    select distinct
        passages.congress, passages.category, passages.session, passages.roll_number, positions.member_id,
        positions.side = passages.start_side as start_right,
        positions.side = case when passages.party = majority.majority_party then 'yes' else 'no' end as majority_right,
        positions.side = party_sides.side as hindsight_right
    from passages
    join positions using (congress, session, roll_number, party)
    join party_sides using (congress, session, roll_number, party)
    join {{ ref('house_majority') }} as majority on majority.congress = passages.congress
)

select
    congress,
    category,
    count(distinct session || '-' || roll_number) as roll_calls,
    count(*) as votes,
    round(avg(start_right::int), 4) as start_share,
    round(avg(majority_right::int), 4) as majority_line_share,
    round(avg(hindsight_right::int), 4) as hindsight_line_share
from scored
group by grouping sets ((congress, category), (congress), ())
order by congress nulls last, category nulls last
