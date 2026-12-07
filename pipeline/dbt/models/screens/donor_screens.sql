-- One file per committee that gave to a House or Senate candidate: donors/<committee_id>.json,
-- shaped like model.screens.DonorScreen. Memo rows are left out of the money.
with gifts as (
    select donor_committee_id, candidate_id, amount_cents, contribution_date
    from {{ ref('contributions') }}
    where donor_kind = 'committee' and not is_memo
),

recipients as (
    select
        gifts.donor_committee_id,
        list(
            {
                'candidate_id': gifts.candidate_id,
                'display_name': candidates.display_name,
                'amount_cents': gifts.amount_cents,
                'contribution_count': gifts.contribution_count
            }
            order by gifts.amount_cents desc, gifts.candidate_id
        ) as recipients
    from (
        select donor_committee_id, candidate_id, cast(sum(amount_cents) as bigint) as amount_cents, count(*) as contribution_count
        from gifts
        group by donor_committee_id, candidate_id
    ) as gifts
    inner join {{ ref('candidates') }} as candidates using (candidate_id)
    group by gifts.donor_committee_id
),

totals as (
    select donor_committee_id, cast(sum(amount_cents) as bigint) as given_cents, max(contribution_date) as filed_thru
    from gifts
    group by donor_committee_id
),

blocs as (
    select donor_committee_id, list({'bloc': bloc, 'rule': rule} order by bloc) as blocs
    from {{ ref('donor_blocs') }}
    group by donor_committee_id
)

select
    'donors/' || totals.donor_committee_id || '.json' as path,
    to_json({
        'schema': 'donor/1',
        'committee_id': totals.donor_committee_id,
        'name': committees.name,
        'blocs': coalesce(blocs.blocs, []),
        'filed_thru': totals.filed_thru,
        'figures': [{'key': 'given_cents', 'label': 'Given to House and Senate candidates', 'value': totals.given_cents}],
        'recipients': recipients.recipients
    }) as body
from totals
inner join recipients using (donor_committee_id)
left join blocs using (donor_committee_id)
left join {{ ref('stg_fec__committees') }} as committees
    on committees.committee_id = totals.donor_committee_id and {{ current_cycle('committees') }}
