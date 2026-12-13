-- Per House committee: itemized individual gifts summed from the filed rows against FEC's own summary figure.
-- FEC's itemized line counts only gift types 15 and 15E: refunds (22Y) and the candidate's own money (15C)
-- sit in other summary columns. Memo rows only detail gifts already counted.
with itemized_rows as (
    select
        committee_id,
        cast(sum(amount_cents) as bigint) as itemized_from_rows_cents,
        max(case when contribution_date <= make_date({{ var('cycle') }}, 12, 31) then contribution_date end) as itemized_rows_thru
    from {{ ref('stg_fec__individual_contributions') }}
    where cycle = {{ var('cycle') }}
        and transaction_type in ('15', '15E') and not is_memo
    group by committee_id
)

select
    committees.candidate_id,
    committees.committee_id,
    itemized_rows.itemized_from_rows_cents,
    itemized_rows.itemized_rows_thru,
    summaries.individual_itemized_cents as itemized_from_summary_cents,
    summaries.individual_unitemized_cents as unitemized_from_summary_cents,
    coalesce(itemized_rows.itemized_from_rows_cents, 0)
        - coalesce(summaries.individual_itemized_cents, 0) as gap_cents,
    summaries.committee_id is not null as has_summary,
    summaries.coverage_end_date
from {{ ref('committees') }} as committees
left join itemized_rows using (committee_id)
left join {{ ref('stg_fec__committee_summaries') }} as summaries using (committee_id)
