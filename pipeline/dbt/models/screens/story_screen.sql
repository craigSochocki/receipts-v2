-- The funding story's money steps: story.json, shaped like model.screens.StoryScreen.
-- Seats count incumbents running again, by party, until seats per Congress replace them
-- in the step after this one (Craig, Dec 6). A sum stays null when nothing is filed.
-- story/1 is the House's story; story/2 carries both chambers.
with members as (
    select
        candidates.party,
        candidates.is_incumbent,
        totals.individual_itemized_cents,
        totals.committee_contributions_cents,
        totals.rows_thru,
        totals.as_of
    from {{ ref('candidates') }} as candidates
    inner join {{ ref('candidate_totals') }} as totals using (candidate_id)
    where candidates.office = 'H'
),

parties as (
    select
        party,
        count(*) filter (where is_incumbent) as seats,
        cast(sum(coalesce(individual_itemized_cents, 0) + coalesce(committee_contributions_cents, 0))
            filter (where individual_itemized_cents is not null or committee_contributions_cents is not null)
            as bigint) as amount_cents
    from members
    group by party
),

blocs as (
    select bloc, rule, cast(sum(amount_cents) as bigint) as amount_cents, cast(sum(contribution_count) as bigint) as contribution_count
    from {{ ref('candidate_bloc_money') }}
    where office = 'H'
    group by bloc, rule
),

overall as (
    select
        cast(sum(individual_itemized_cents) as bigint) as individual_cents,
        cast(sum(committee_contributions_cents) as bigint) as committee_cents,
        max(rows_thru) as filed_thru,
        max(as_of) as summary_as_of
    from members
),

party_lines as (
    select
        list({'party': party, 'seats': seats, 'amount_cents': amount_cents} order by seats desc, party) as parties,
        list({'key': 'seats:' || coalesce(party, 'not-filed'), 'label': 'Seats held, ' || coalesce(party, 'party not filed'), 'value': seats} order by seats desc, party)
            || list({'key': 'party:' || coalesce(party, 'not-filed'), 'label': 'Money to ' || coalesce(party, 'party not filed'), 'value': amount_cents} order by seats desc, party)
            as figures
    from parties
),

bloc_lines as (
    select
        list({'bloc': bloc, 'rule': rule, 'amount_cents': amount_cents, 'contribution_count': contribution_count} order by bloc) as blocs,
        list({'key': 'bloc:' || bloc, 'label': 'Gifts matched to ' || bloc, 'value': amount_cents} order by bloc) as figures
    from blocs
)

select
    'story.json' as path,
    to_json({
        'schema': 'story/1',
        'filed_thru': overall.filed_thru,
        'summary_as_of': overall.summary_as_of,
        'seats_basis': 'incumbents_running',
        'figures': [
            {'key': 'individual_cents', 'label': 'Individual gifts', 'value': overall.individual_cents},
            {'key': 'committee_cents', 'label': 'Committee gifts', 'value': overall.committee_cents}
        ] || party_lines.figures || coalesce(bloc_lines.figures, []),
        'parties': party_lines.parties,
        'individual_cents': overall.individual_cents,
        'committee_cents': overall.committee_cents,
        'blocs': coalesce(bloc_lines.blocs, [])
    }) as body
from overall, party_lines, bloc_lines
