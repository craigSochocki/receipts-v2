-- Totals stay null, not 0, for a candidate with nothing filed yet, so the site can show dashes.
-- rows_thru is the latest gift date among the rows counted in the totals; FILED THRU shows it beside as_of.
-- A gift dated after the cycle's last day is a filer error (one 2026 filing dates three gifts 01/01/3312),
-- so the date maxes ignore those dates; the rows themselves still count in the sums.
-- fec_summary_status compares FEC's raw gift rows with FEC's own summary, committee by committee, and never blocks:
--   filings_disagree  the rows add up to more than the summary (e.g. a gift over the limit filed at full value)
--   summary_missing   there are rows but FEC has no summary for the committee yet
--   behind            the rows add up to less, because the bulk file runs behind the summary
--   matches           every committee's rows equal its summary
with individual as (
    select
        candidate_id,
        cast(sum(coalesce(itemized_from_rows_cents, itemized_from_summary_cents)) as bigint) as individual_itemized_cents,
        cast(sum(unitemized_from_summary_cents) as bigint) as individual_unitemized_cents,
        case
            when bool_or(itemized_from_rows_cents is not null and not has_summary) then 'summary_missing'
            when bool_or(gap_cents > 0) then 'filings_disagree'
            when bool_or(gap_cents < 0) then 'behind'
            else 'matches'
        end as fec_summary_status,
        max(coverage_end_date) as as_of,
        max(itemized_rows_thru) as itemized_rows_thru
    from {{ ref('member_total_gap') }}
    group by candidate_id
),

committee as (
    select
        candidate_id,
        cast(sum(amount_cents) as bigint) as committee_contributions_cents,
        max(case when contribution_date <= make_date({{ var('cycle') }}, 12, 31) then contribution_date end) as committee_rows_thru
    from {{ ref('contributions') }}
    where donor_kind = 'committee' and not is_memo
    group by candidate_id
)

select
    individual.candidate_id,
    candidates.office,
    individual.individual_itemized_cents,
    individual.individual_unitemized_cents,
    individual.fec_summary_status,
    committee.committee_contributions_cents,
    individual.as_of,
    greatest(individual.itemized_rows_thru, committee.committee_rows_thru) as rows_thru
from individual
inner join {{ ref('candidates') }} as candidates using (candidate_id)
left join committee using (candidate_id)
