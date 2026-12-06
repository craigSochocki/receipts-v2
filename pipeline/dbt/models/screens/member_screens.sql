-- One file per House candidate: members/<candidate_id>.json, shaped like model.screens.MemberScreen.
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
    from {{ ref('house_candidate_bloc_money') }}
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
        'ledger_pages': coalesce(ledger_refs.ledger_pages, [])
    }) as body
from {{ ref('house_candidates') }} as candidates
inner join {{ ref('house_candidate_totals') }} as totals using (candidate_id)
left join bloc_lines using (candidate_id)
left join ledger_refs using (candidate_id)
