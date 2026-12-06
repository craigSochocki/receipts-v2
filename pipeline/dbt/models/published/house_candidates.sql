select
    candidates.candidate_id,
    candidates.name as filed_name,
    names.display_name,
    candidates.party,
    candidates.office_state as state,
    candidates.district
from {{ ref('stg_fec__candidates') }} as candidates
inner join {{ ref('int_candidate_display_names') }} as names using (candidate_id)
where candidates.candidate_id in (select candidate_id from {{ ref('house_committees') }})
order by candidates.candidate_id
