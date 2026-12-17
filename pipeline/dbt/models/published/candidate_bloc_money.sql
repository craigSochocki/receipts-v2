select
    contributions.candidate_id,
    contributions.office,
    blocs.bloc,
    blocs.rule,
    cast(sum(contributions.amount_cents) as bigint) as amount_cents,
    count(*) as contribution_count
from {{ ref('contributions') }} as contributions
inner join {{ ref('donor_blocs') }} as blocs using (donor_committee_id)
where contributions.donor_kind = 'committee' and not contributions.is_memo
    -- A conduit passes on its donors' earmarks; that money is the donors', not the conduit's bloc (Dec 17).
    and contributions.donor_committee_id not in {{ receipts_rules.conduit_committee_ids() }}
group by contributions.candidate_id, contributions.office, blocs.bloc, blocs.rule
