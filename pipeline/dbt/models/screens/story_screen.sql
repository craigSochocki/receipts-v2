-- The funding story: story.json, shaped like model.screens.StoryScreen. The money steps read the House;
-- congresses carries every House and Senate seat in the 119th and 120th, with its party and both clean marks.
-- A sum stays null when nothing is filed.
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
        list({'party': party, 'amount_cents': amount_cents} order by amount_cents desc nulls last, party) as parties,
        list({'key': 'party:' || coalesce(party, 'not-filed'), 'label': 'Money to ' || coalesce(party, 'party not filed'), 'value': amount_cents} order by amount_cents desc nulls last, party)
            as figures
    from parties
),

bloc_lines as (
    select
        list({'bloc': bloc, 'rule': rule, 'amount_cents': amount_cents, 'contribution_count': contribution_count} order by bloc) as blocs,
        list({'key': 'bloc:' || bloc, 'label': 'Gifts matched to ' || bloc, 'value': amount_cents} order by bloc) as figures
    from blocs
),

seats as (
    -- Seating order: Democrats, then independents and others, then Republicans, then seats not filled yet,
    -- each by state and district or Senate class. An independent sits with the party they caucus with.
    select
        seats.congress,
        seats.chamber,
        seats.state || '-' || case seats.chamber when 'H' then seats.district else 'S' || seats.senate_class end as seat,
        seats.party,
        seats.caucus,
        seats.name,
        seats.candidate_id,
        seats.basis,
        seats.candidate_id is not null as money_matched,
        current_marks.mark as current_mark,
        current_marks.years as current_years,
        career_marks.mark as career_mark,
        case
            when seats.name is null and seats.bioguide_id is null then 5
            when coalesce(seats.caucus, seats.party) = 'Democrat' and seats.party = 'Democrat' then 1
            when coalesce(seats.caucus, seats.party) = 'Democrat' then 2
            when coalesce(seats.caucus, seats.party) = 'Republican' and seats.party = 'Republican' then 4
            when coalesce(seats.caucus, seats.party) = 'Republican' then 3
            else 2
        end as side,
        coalesce(seats.district, cast(seats.senate_class as varchar)) as place
    from {{ ref('seats') }} as seats
    left join {{ ref('clean_marks') }} as current_marks
        on current_marks.congress = seats.congress and current_marks.candidate_id = seats.candidate_id
        and current_marks.mark_kind = 'current'
    left join {{ ref('clean_marks') }} as career_marks
        on career_marks.congress = seats.congress and career_marks.candidate_id = seats.candidate_id
        and career_marks.mark_kind = 'career'
),

seat_figures as (
    select congress, chamber, 'seats:' || coalesce(party, 'empty') as key,
        coalesce('Seats, ' || party, 'Seats not filled yet') as label, count(*) as value, min(side) as sort_key
    from seats
    group by all
    union all
    select seats.congress, seats.chamber, kinds.kind || ':' || marks.mark,
        kinds.label || ': ' || replace(marks.mark, '_', ' '),
        count(seats.seat) filter (
            where (case kinds.kind when 'current' then seats.current_mark else seats.career_mark end) = marks.mark
        ),
        10 + kinds.position * 3 + marks.position
    from seats
    cross join (values ('current', 'Clean', 0), ('career', 'Career Clean', 1)) as kinds(kind, label, position)
    cross join (values ('clean', 0), ('not_clean', 1), ('no_money', 2)) as marks(mark, position)
    group by all
),

congresses as (
    select list({
        'congress': congress,
        'chamber': chamber,
        'seats': seats,
        'figures': figures
    } order by congress, chamber) as congresses
    from (
        select congress, chamber, list({
            'seat': seat, 'party': party, 'caucus': caucus, 'name': name, 'candidate_id': candidate_id,
            'basis': basis, 'money_matched': money_matched, 'current_mark': current_mark,
            'current_years': current_years, 'career_mark': career_mark
        } order by side, seat) as seats
        from seats
        group by all
    ) as seated
    join (
        select congress, chamber,
            list({'key': key, 'label': label, 'value': cast(value as bigint)} order by sort_key, key) as figures
        from seat_figures
        group by all
    ) as counted using (congress, chamber)
),

results as (
    -- Call the Map is credited wherever its results appear, and civicAPI for any row it supplied.
    select
        max(races.count_updated_utc) as results_as_of,
        [{'text': 'Election results: Call the Map, CC BY 4.0', 'url': 'https://www.callthemap.com/results'}]
            || case when bool_or(races.source ilike 'civicapi%') then [{
                'text': 'Some results: civicAPI (civicapi.org), compiled from state and county election offices',
                'url': null
            }] else [] end as credits
    from {{ ref('stg_callthemap__races') }} as races
    where races.office in ('House', 'Senate')
)

select
    'story.json' as path,
    to_json({
        'schema': 'story/2',
        'filed_thru': overall.filed_thru,
        'summary_as_of': overall.summary_as_of,
        'results_as_of': results.results_as_of,
        'figures': [
            {'key': 'individual_cents', 'label': 'Individual gifts', 'value': overall.individual_cents},
            {'key': 'committee_cents', 'label': 'Committee gifts', 'value': overall.committee_cents}
        ] || party_lines.figures || coalesce(bloc_lines.figures, []),
        'parties': party_lines.parties,
        'individual_cents': overall.individual_cents,
        'committee_cents': overall.committee_cents,
        'blocs': coalesce(bloc_lines.blocs, []),
        'congresses': congresses.congresses,
        'credits': results.credits
    }) as body
from overall, party_lines, bloc_lines, congresses, results
