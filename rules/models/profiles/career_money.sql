{#- What a member raised in every race on record, cycle by cycle and campaign by campaign (Craig, Dec 16, 2026:
    "not just 2026 but also the option for all cycles"; picked "Switch plus race bars"). Every FEC candidate ID the
    member has run under counts, House, Senate and President alike, each from that campaign's own summary report.
    Contributions are from people, from PACs and other committees, and from parties; loans, transfers and the
    candidate's own money are left out of them. The candidate's own contributions sit beside them as own_cents (Craig,
    Dec 17, 2026: "Add it as its own line"); their loans stay out, since a loan can be paid back. -#}
{{ config(materialized='table') }}
{%- set current_cycle = var('cycle') -%}
with {{ money_windows(current_cycle) }},

member_ids as (
    -- The member's newest Congress names the IDs; any Congress would name the same ones.
    select distinct candidate_id, fec_id
    from windows
    where mark_kind = 'career'
        and congress = (select max(congress) from windows as newest where newest.candidate_id = windows.candidate_id)
)

select
    member_ids.candidate_id,
    cast(summaries.cycle as bigint) as cycle,
    summaries.candidate_id as fec_id,
    case left(summaries.candidate_id, 1) when 'H' then 'House' when 'S' then 'Senate' when 'P' then 'President' end
        as office,
    coalesce(summaries.individual_contributions_cents, 0) + coalesce(summaries.committee_contributions_cents, 0)
        + coalesce(summaries.party_contributions_cents, 0) as contributions_cents,
    coalesce(summaries.individual_contributions_cents, 0) as individual_cents,
    coalesce(summaries.committee_contributions_cents, 0) as committee_cents,
    coalesce(summaries.party_contributions_cents, 0) as party_cents,
    coalesce(summaries.candidate_contributions_cents, 0) as own_cents,
    summaries.total_receipts_cents,
    summaries.coverage_end_date,
    summaries.source_file
from member_ids
join {{ ref('stg_fec__campaign_summaries') }} as summaries on summaries.candidate_id = member_ids.fec_id
where coalesce(summaries.total_receipts_cents, 0) <> 0 or coalesce(summaries.individual_contributions_cents, 0) <> 0
