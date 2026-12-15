-- Independent expenditures for or against a House or Senate candidate, every cycle loaded. This cycle comes from
-- FEC's itemized file, as last amended; older cycles from pas2's 24E (support) and 24A (oppose) rows.
-- A row the spender filed with no candidate ID is placed by name and race when exactly one candidate fits
-- (candidate_matched_by says which). Rows still without a candidate, or with no stance, are left out and listed in
-- outside_spending_unplaced.
with itemized as (
    select
        cycle,
        spender_committee_id,
        candidate_id,
        candidate_matched_by,
        stance,
        election,
        amount_cents,
        expenditure_date,
        file_number,
        transaction_id,
        image_number,
        file_number || '/' || transaction_id as source_id,
        source_file
    from {{ ref('int_independent_expenditures') }}
),

older_cycles as (
    select
        cycle,
        committee_id as spender_committee_id,
        candidate_id,
        'filed' as candidate_matched_by,
        case transaction_type when '24E' then 'support' when '24A' then 'oppose' end as stance,
        {{ election_kind('election_code') }} as election,
        amount_cents,
        contribution_date as expenditure_date,
        file_number,
        transaction_id,
        image_number,
        source_id,
        source_file
    from {{ ref('stg_fec__committee_contributions') }}
    where transaction_type in ('24E', '24A') and cycle < {{ var('cycle') }}
),

expenditures as (
    select * from itemized
    union all
    select * from older_cycles
)

select
    cast(expenditures.cycle as bigint) as cycle,
    expenditures.spender_committee_id,
    coalesce(spenders.committee_type in (select committee_type from {{ ref('party_committee_types') }}), false)
        as spender_is_party,
    expenditures.candidate_id,
    expenditures.candidate_matched_by,
    expenditures.stance,
    expenditures.election,
    expenditures.amount_cents,
    expenditures.expenditure_date,
    expenditures.file_number,
    expenditures.transaction_id,
    expenditures.image_number,
    expenditures.source_id,
    expenditures.source_file
from expenditures
left join {{ ref('stg_fec__committees') }} as spenders
    on spenders.committee_id = expenditures.spender_committee_id and spenders.cycle = expenditures.cycle
where expenditures.candidate_id is not null and expenditures.stance is not null
