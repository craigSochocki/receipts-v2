-- This cycle's itemized expenditures, as last amended, that name no candidate ID or no stance, so no candidate's
-- marks can count them. Listed for the nightly log; they don't block the publish.
select
    spender_committee_id,
    file_number,
    transaction_id,
    amount_cents,
    case when candidate_id is null then 'no candidate ID' else 'no stance' end as reason
from {{ ref('int_independent_expenditures') }}
where candidate_id is null or stance is null
