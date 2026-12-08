-- Where a House forecast starts (step 5 choice 5): the schedule's own sort. A bill under suspension of the
-- rules starts at both parties yes; a bill under a rule starts at the majority yes and the minority no.
-- One row per scheduled bill, week and party. Items pulled from the week, or that name no single bill, get none.
with items as (
    select distinct congress, week_date, bill_key, category
    from {{ ref('stg_house__floor_schedule') }}
    where category in ('suspension', 'rule') and bill_key is not null and removed_at is null
)

select
    items.congress,
    items.week_date,
    items.bill_key,
    items.category,
    parties.party,
    case
        when items.category = 'suspension' then 'yes'
        when parties.party = majority.majority_party then 'yes'
        else 'no'
    end as start_side
from items
join {{ ref('house_majority') }} as majority on majority.congress = items.congress
cross join (values ('D'), ('R')) as parties (party)
