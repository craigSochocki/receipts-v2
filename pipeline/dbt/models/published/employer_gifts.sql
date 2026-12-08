-- Individual gifts summed by candidate and employer as filed (live-layer plan choice 2), so the ask box can
-- answer "who works where" without loading millions of single gifts into D1. Employers are trimmed and
-- upper-cased and nothing more: spellings are never merged here. A blank employer groups as null ("not filed").
-- The rows are the ones the member totals count: this cycle's itemized gift types 15 and 15E, memos left out.
select
    committees.candidate_id,
    committees.office,
    nullif(upper(trim(gifts.employer)), '') as employer,
    cast(sum(gifts.amount_cents) as bigint) as amount_cents,
    cast(count(*) as bigint) as contribution_count,
    max(gifts.contribution_date) as rows_thru
from {{ ref('stg_fec__individual_contributions') }} as gifts
inner join {{ ref('committees') }} as committees using (committee_id)
where gifts.cycle = {{ var('cycle') }}
    and gifts.transaction_type in ('15', '15E') and not gifts.is_memo
group by all
