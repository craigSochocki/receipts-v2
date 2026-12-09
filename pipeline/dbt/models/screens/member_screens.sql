-- One file per House or Senate candidate: members/<candidate_id>.json, shaped like model.screens.MemberScreen.
with bloc_lines as (
    select
        candidate_id,
        list(
            {'bloc': bloc, 'rule': rule, 'amount_cents': amount_cents, 'contribution_count': contribution_count}
            order by bloc
        ) as blocs,
        list(
            {'key': 'bloc:' || bloc, 'label': 'Gifts matched to ' || bloc, 'value': amount_cents}
            order by bloc
        ) as bloc_figures
    from {{ ref('candidate_bloc_money') }}
    group by candidate_id
),

-- The ten biggest givers by what was kept, memos left out and refunds netted. A committee is one giver by its ID; a
-- person is one giver by name and city (two people of one name in one city would merge: a rule choice, flagged).
donor_blocs as (
    select donor_committee_id, list(bloc order by bloc) as blocs
    from {{ ref('donor_blocs') }}
    group by donor_committee_id
),

givers as (
    select
        contributions.candidate_id,
        coalesce(contributions.donor_committee_id, lower(coalesce(contributions.contributor_name, '')) || '|' || coalesce(contributions.city, '')) as giver_key,
        any_value(coalesce(contributions.contributor_name, 'Name not filed')) as name,
        any_value(contributions.donor_kind) as kind,
        any_value(contributions.donor_committee_id) as committee_id,
        any_value(contributions.city) as city,
        sum(contributions.amount_cents) as amount_cents,
        count(*) as gift_count,
        any_value(coalesce(donor_blocs.blocs, [])) as blocs
    from {{ ref('contributions') }} as contributions
    left join donor_blocs using (donor_committee_id)
    where not contributions.is_memo
    group by contributions.candidate_id, giver_key
    having sum(contributions.amount_cents) > 0
),

top_givers as (
    select
        candidate_id,
        list(
            {'name': name, 'kind': kind, 'committee_id': committee_id, 'city': city, 'amount_cents': amount_cents,
             'gift_count': gift_count, 'blocs': blocs}
            order by amount_cents desc, name, giver_key
        ) as top_donors
    from (
        select *, row_number() over (partition by candidate_id order by amount_cents desc, name, giver_key) as place
        from givers
    )
    where place <= 10
    group by candidate_id
),

ledger_refs as (
    select
        candidate_id,
        list(
            {'path': path, 'committee_id': committee_id, 'file_number': file_number, 'page': page, 'rows': row_count}
            order by committee_id, length(file_number), file_number, page
        ) as ledger_pages
    from {{ ref('ledger_pages') }}
    group by candidate_id
)

select
    'members/' || candidates.candidate_id || '.json' as path,
    to_json({
        'schema': 'member/1',
        'candidate_id': candidates.candidate_id,
        'display_name': candidates.display_name,
        'party': candidates.party,
        'state': candidates.state,
        'district': candidates.district,
        'is_incumbent': candidates.is_incumbent,
        'filed_thru': totals.rows_thru,
        'summary_as_of': totals.as_of,
        'summary_status': totals.fec_summary_status,
        'figures': [
            {'key': 'individual_itemized_cents', 'label': 'Individual gifts', 'value': totals.individual_itemized_cents},
            {'key': 'committee_contributions_cents', 'label': 'Committee gifts', 'value': totals.committee_contributions_cents}
        ] || coalesce(bloc_lines.bloc_figures, []),
        'blocs': coalesce(bloc_lines.blocs, []),
        'top_donors': coalesce(top_givers.top_donors, []),
        'ledger_pages': coalesce(ledger_refs.ledger_pages, [])
    }) as body
from {{ ref('candidates') }} as candidates
inner join {{ ref('candidate_totals') }} as totals using (candidate_id)
left join bloc_lines using (candidate_id)
left join top_givers using (candidate_id)
left join ledger_refs using (candidate_id)
