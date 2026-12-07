-- Per spender, this cycle's itemized independent expenditures against the same spender's 24E and 24A rows in pas2.
-- A mark, not a block: the two files are processed separately and pas2 can trail the itemized file.
with itemized as (
    select spender_committee_id, sum(amount_cents) as itemized_cents
    from {{ ref('outside_spending') }}
    where cycle = {{ var('cycle') }}
    group by spender_committee_id
),

pas2 as (
    select committee_id as spender_committee_id, sum(amount_cents) as pas2_cents
    from {{ ref('stg_fec__committee_contributions') }}
    where cycle = {{ var('cycle') }} and transaction_type in ('24E', '24A')
    group by committee_id
)

select
    spender_committee_id,
    coalesce(itemized.itemized_cents, 0) as itemized_cents,
    coalesce(pas2.pas2_cents, 0) as pas2_cents,
    case
        when coalesce(itemized.itemized_cents, 0) = coalesce(pas2.pas2_cents, 0) then 'matches' else 'differs'
    end as status
from itemized
full outer join pas2 using (spender_committee_id)
