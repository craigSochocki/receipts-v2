-- Publish-blocking check 1: for every House committee, the individual gifts we publish are exactly the rows
-- FEC's raw bulk file holds for it this cycle, in count and in dollars. A gap can only be our own bug: a dropped
-- row or a double count. Whether FEC's raw file agrees with FEC's summary is a separate question that marks,
-- not blocks.
with raw_rows as (
    select committee_id, count(*) as row_count, sum(amount_cents) as amount_cents
    from {{ ref('stg_fec__individual_contributions') }}
    where cycle = {{ var('cycle') }}
        and committee_id in (select committee_id from {{ ref('committees') }})
    group by committee_id
),

published_rows as (
    select committee_id, count(*) as row_count, sum(amount_cents) as amount_cents
    from {{ ref('contributions') }}
    where donor_kind = 'individual'
    group by committee_id
)

select
    committee_id,
    raw_rows.row_count as raw_row_count,
    published_rows.row_count as published_row_count,
    raw_rows.amount_cents as raw_amount_cents,
    published_rows.amount_cents as published_amount_cents
from raw_rows
full outer join published_rows using (committee_id)
where raw_rows.row_count is distinct from published_rows.row_count
    or raw_rows.amount_cents is distinct from published_rows.amount_cents
