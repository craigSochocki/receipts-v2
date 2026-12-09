-- The money group of each member who holds or held a seat, by what their own campaign took this cycle: the same rule as
-- groupOf in site/src/lib/story.ts. AIPAC's PAC money puts a member in aipac even when corporate PACs gave too; then
-- corporate PAC money, corporate; other money filed, other; nothing filed, none. A member who did not run this cycle
-- has nothing filed, so reads none. One row per Bioguide ID, by the member's newest seat.
with newest as (
    select bioguide_id, candidate_id
    from {{ ref('seats') }}
    where bioguide_id is not null and candidate_id is not null
    qualify row_number() over (partition by bioguide_id order by congress desc, candidate_id) = 1
),

blocs as (
    select candidate_id, bool_or(bloc = 'aipac') as aipac, bool_or(bloc = 'corporate_pac') as corporate
    from {{ ref('candidate_bloc_money') }}
    group by candidate_id
)

select
    newest.bioguide_id,
    newest.candidate_id,
    case
        when totals.individual_itemized_cents is null and totals.committee_contributions_cents is null then 'none'
        when coalesce(blocs.aipac, false) then 'aipac'
        when coalesce(blocs.corporate, false) then 'corporate'
        else 'other'
    end as money_group
from newest
left join {{ ref('candidate_totals') }} as totals using (candidate_id)
left join blocs using (candidate_id)
