-- This cycle's itemized expenditures, as last amended, that no candidate's marks can count: no candidate ID and no
-- single candidate fits the name and race the spender filed, or no stance. Listed for the nightly log; they don't
-- block the publish.
select
    spender_committee_id,
    file_number,
    transaction_id,
    amount_cents,
    target_name,
    target_office,
    target_state,
    target_district,
    case
        when candidate_id is not null then 'no stance'
        when target_name is null or target_office not in ('H', 'S') or target_office is null
            then 'no candidate ID, and no House or Senate name to place it'
        else 'no candidate ID, and no single candidate fits its name and race'
    end as reason
from {{ ref('int_independent_expenditures') }}
where candidate_id is null or stance is null
