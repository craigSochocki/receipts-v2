{#- What a member raised inside each clean mark's window, from their campaigns' own summary reports
    (weball for closed cycles, webl for the current one), so the funding factor's denominator covers
    the same cycles as the mark it sits beside (Craig, Dec 21, 2026: "Match the window"). Raised is
    the career_money definition: individual contributions (the summaries carry no itemized split),
    plus other-committee and party-committee contributions; the candidate's own money, loans and
    transfers are not in it. Every window gets a row, zeros when no campaign summary in the window
    reports any of it. -#}
{%- set current_cycle = var('cycle') -%}
with {{ money_windows(current_cycle) }},

window_list as (
    select distinct congress, candidate_id, mark_kind, years, first_cycle from windows
),

summed as (
    select
        windows.congress, windows.candidate_id, windows.mark_kind,
        sum(coalesce(summaries.individual_contributions_cents, 0)) as individual_cents,
        sum(coalesce(summaries.committee_contributions_cents, 0)) as committee_cents,
        sum(coalesce(summaries.party_contributions_cents, 0)) as party_cents
    from windows
    join {{ ref('stg_fec__campaign_summaries') }} as summaries
        on summaries.candidate_id = windows.fec_id and summaries.cycle >= windows.first_cycle
    group by all
)

select
    cast(window_list.congress as bigint) as congress,
    window_list.candidate_id,
    window_list.mark_kind,
    window_list.years,
    cast(coalesce(summed.individual_cents, 0) as bigint) as individual_cents,
    cast(coalesce(summed.committee_cents, 0) as bigint) as committee_cents,
    cast(coalesce(summed.party_cents, 0) as bigint) as party_cents,
    cast(
        coalesce(summed.individual_cents, 0) + coalesce(summed.committee_cents, 0)
        + coalesce(summed.party_cents, 0) as bigint
    ) as total_raised_cents
from window_list
left join summed using (congress, candidate_id, mark_kind)
