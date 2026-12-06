-- Totals stay null, not 0, for a candidate with nothing filed yet, so the site can show dashes.
with individual as (
    select
        candidate_id,
        cast(sum(coalesce(itemized_from_rows_cents, itemized_from_summary_cents)) as bigint) as individual_itemized_cents,
        max(coverage_end_date) as as_of
    from {{ ref('member_total_gap') }}
    group by candidate_id
),

committee as (
    select candidate_id, cast(sum(amount_cents) as bigint) as committee_contributions_cents
    from {{ ref('house_contributions') }}
    where donor_kind = 'committee' and not is_memo
    group by candidate_id
)

select
    individual.candidate_id,
    individual.individual_itemized_cents,
    committee.committee_contributions_cents,
    individual.as_of
from individual
left join committee using (candidate_id)
