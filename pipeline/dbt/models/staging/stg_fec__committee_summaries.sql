-- FEC repeats a committee once per linked candidate ID (CAND_ID), with the same figures, so those copies collapse.
-- A committee can also carry a partial-period row beside its cycle-to-date row; the cycle-to-date row is the one
-- whose coverage starts first. Two different rows that start on the same day are both kept and fail the unique test.
with summaries as (
    select distinct
        CMTE_ID as committee_id,
        {{ to_cents('INDV_ITEM_CONTB') }} as individual_itemized_cents,
        {{ to_cents('INDV_UNITEM_CONTB') }} as individual_unitemized_cents,
        {{ to_date('CVG_END_DT', '%Y%m%d') }} as coverage_end_date,
        CVG_START_DT as coverage_start
    from {{ raw_fec_csv('committee_summary', 'committee_summary_' ~ var('cycle') ~ '.csv') }}
)

select
    committee_id,
    individual_itemized_cents,
    individual_unitemized_cents,
    coverage_end_date,
    'committee_summary' as source_file
from summaries
qualify rank() over (partition by committee_id order by coverage_start) = 1
