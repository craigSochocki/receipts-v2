select
    candidates.candidate_id,
    candidates.office,
    candidates.name as filed_name,
    names.display_name,
    candidates.party,
    candidates.office_state as state,
    candidates.district,
    coalesce(candidates.incumbency = 'I', false) as is_incumbent
from {{ ref('stg_fec__candidates') }} as candidates
inner join {{ ref('int_candidate_display_names') }} as names using (candidate_id)
where {{ current_cycle('candidates') }}
    and candidates.candidate_id in (select candidate_id from {{ ref('committees') }})
order by candidates.candidate_id
