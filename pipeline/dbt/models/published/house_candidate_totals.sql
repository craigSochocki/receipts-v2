-- Totals stay null, not 0, for a candidate with nothing filed yet, so the site can show dashes.
-- rows_behind_summary marks a candidate whose filed rows add up to less than FEC's summary, so the
-- site can say some gifts are not in FEC's bulk file yet.
with individual as (
    select
        candidate_id,
        cast(sum(coalesce(itemized_from_rows_cents, itemized_from_summary_cents)) as bigint) as individual_itemized_cents,
        coalesce(bool_or(gap_cents < 0), false) as rows_behind_summary,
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
    individual.rows_behind_summary,
    committee.committee_contributions_cents,
    individual.as_of
from individual
left join committee using (candidate_id)
