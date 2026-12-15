-- FEC's itemized independent expenditures (Schedule E) for this cycle, every row as filed, amendments included.
-- A few rows carry their IDs in lowercase; FEC's IDs are uppercase.
select
    upper(nullif(spe_id, '')) as spender_committee_id,
    upper(nullif(cand_id, '')) as candidate_id,
    -- The race and name the spender filed, used to place a row that names no candidate ID.
    nullif(trim(cand_name), '') as target_name,
    upper(nullif(trim(can_office), '')) as target_office,
    upper(nullif(trim(can_office_state), '')) as target_state,
    nullif(trim(can_office_dis), '') as target_district,
    {{ election_kind('ele_type') }} as election,
    case sup_opp when 'S' then 'support' when 'O' then 'oppose' end as stance,
    {{ to_cents('exp_amo') }} as amount_cents,
    coalesce({{ to_date('dissem_dt', '%d-%b-%y') }}, {{ to_date('exp_date', '%d-%b-%y') }}) as expenditure_date,
    file_num as file_number,
    nullif(prev_file_num, '') as previous_file_number,
    tran_id as transaction_id,
    image_num as image_number,
    {{ var('cycle') }} as cycle,
    'ie' as source_file
from {{ raw_fec_csv('ie', 'independent_expenditure_' ~ var('cycle') ~ '.csv') }}
