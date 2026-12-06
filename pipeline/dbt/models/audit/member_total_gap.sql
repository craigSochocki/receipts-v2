-- Per House committee: itemized individual money summed from the filed rows against FEC's own summary figure.
-- Memo rows are left out of the sum; refunds (negative rows) count as filed.
with itemized_rows as (
    select committee_id, cast(sum(amount_cents) as bigint) as itemized_from_rows_cents
    from {{ ref('stg_fec__individual_contributions') }}
    where not is_memo
    group by committee_id
)

select
    committees.candidate_id,
    committees.committee_id,
    itemized_rows.itemized_from_rows_cents,
    summaries.individual_itemized_cents as itemized_from_summary_cents,
    coalesce(itemized_rows.itemized_from_rows_cents, 0)
        - coalesce(summaries.individual_itemized_cents, 0) as gap_cents,
    summaries.committee_id is not null as has_summary,
    summaries.coverage_end_date
from {{ ref('house_committees') }} as committees
left join itemized_rows using (committee_id)
left join {{ ref('stg_fec__committee_summaries') }} as summaries using (committee_id)
