-- One file, donors.json: the committees that gave the most to House and Senate candidates this cycle,
-- most first, shaped like model.screens.DonorIndexScreen. It counts the same gifts as donor_screens, so
-- every listed committee has its own donors/<committee_id>.json.
{% set listed = 500 %}

with gifts as (
    select contributions.donor_committee_id, contributions.candidate_id, contributions.amount_cents, contributions.contribution_date
    from {{ ref('contributions') }} as contributions
    inner join {{ ref('candidates') }} as candidates using (candidate_id)
    where contributions.donor_kind = 'committee' and not contributions.is_memo
),

totals as (
    select
        donor_committee_id,
        cast(sum(amount_cents) as bigint) as given_cents,
        count(distinct candidate_id) as recipient_count,
        max(contribution_date) as filed_thru
    from gifts
    group by donor_committee_id
),

ranked as (
    select *, row_number() over (order by given_cents desc, donor_committee_id) as rank
    from totals
),

blocs as (
    select donor_committee_id, list({'bloc': bloc, 'rule': rule} order by bloc) as blocs
    from {{ ref('donor_blocs') }}
    group by donor_committee_id
),

listed as (
    select
        ranked.rank,
        ranked.filed_thru,
        {
            'committee_id': ranked.donor_committee_id,
            'name': committees.name,
            'blocs': coalesce(blocs.blocs, []),
            'given_cents': ranked.given_cents,
            'recipient_count': ranked.recipient_count
        } as line
    from ranked
    left join blocs using (donor_committee_id)
    left join {{ ref('stg_fec__committees') }} as committees
        on committees.committee_id = ranked.donor_committee_id and {{ current_cycle('committees') }}
    where ranked.rank <= {{ listed }}
)

select
    'donors.json' as path,
    to_json({
        'schema': 'donors/1',
        'filed_thru': (select max(filed_thru) from listed),
        'donor_count': (select count(*) from totals),
        'donors': coalesce((select list(line order by rank) from listed), [])
    }) as body
