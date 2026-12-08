-- The explore file: explore.json, shaped like model.screens.ExploreScreen. Every seat of the current Congress,
-- the newest in seats, with this cycle's money to the candidate who holds or won it, its blocs and both clean marks.
-- AIPAC's earmarks sit inside the individual gifts, so they are carried apart for the app to take out.
-- A sum stays null when nothing is filed, and for a seat with no winner yet.
with current_seats as (
    select *
    from {{ ref('seats') }}
    where congress = (select max(congress) from {{ ref('seats') }})
),

seat_blocs as (
    select
        candidate_id,
        list({'bloc': bloc, 'rule': rule, 'amount_cents': amount_cents, 'contribution_count': contribution_count}
            order by bloc) as blocs
    from {{ ref('candidate_bloc_money') }}
    group by candidate_id
),

aipac_earmarks as (
    select committees.candidate_id, cast(sum(earmarks.amount_cents) as bigint) as aipac_earmark_cents
    from {{ ref('stg_fec__individual_contributions') }} as earmarks
    inner join {{ ref('committees') }} as committees using (committee_id)
    where {{ current_cycle('earmarks') }}
        and earmarks.transaction_type = '15E' and not earmarks.is_memo
        and earmarks.other_id in (select committee_id from {{ ref('named_committees') }} where key = 'aipac')
    group by committees.candidate_id
),

seat_money as (
    select
        current_seats.congress,
        current_seats.chamber,
        current_seats.state || '-' || case current_seats.chamber
            when 'H' then current_seats.district else 'S' || current_seats.senate_class end as seat,
        current_seats.party,
        current_seats.caucus,
        current_seats.name,
        current_seats.candidate_id,
        totals.individual_itemized_cents,
        totals.individual_unitemized_cents,
        aipac_earmarks.aipac_earmark_cents,
        totals.committee_contributions_cents,
        totals.rows_thru,
        totals.as_of,
        coalesce(seat_blocs.blocs, []) as blocs,
        current_marks.mark as current_mark,
        career_marks.mark as career_mark
    from current_seats
    left join {{ ref('candidate_totals') }} as totals using (candidate_id)
    left join seat_blocs using (candidate_id)
    left join aipac_earmarks using (candidate_id)
    left join {{ ref('clean_marks') }} as current_marks
        on current_marks.congress = current_seats.congress and current_marks.candidate_id = current_seats.candidate_id
        and current_marks.mark_kind = 'current'
    left join {{ ref('clean_marks') }} as career_marks
        on career_marks.congress = current_seats.congress and career_marks.candidate_id = current_seats.candidate_id
        and career_marks.mark_kind = 'career'
),

chamber_figures as (
    select
        chambers.position,
        [
            {'key': chambers.code || ':individual_cents', 'label': chambers.name || ' individual gifts',
                'value': cast(sum(seat_money.individual_itemized_cents) as bigint)},
            {'key': chambers.code || ':committee_cents', 'label': chambers.name || ' committee gifts',
                'value': cast(sum(seat_money.committee_contributions_cents) as bigint)}
        ] as figures
    from (values ('H', 'house', 'House', 0), ('S', 'senate', 'Senate', 1)) as chambers(chamber, code, name, position)
    left join seat_money using (chamber)
    group by chambers.position, chambers.code, chambers.name
),

bloc_figures as (
    select list({'key': 'bloc:' || line.bloc, 'label': 'Gifts matched to ' || line.bloc, 'value': line.amount_cents}
        order by line.bloc) as figures
    from (
        select bloc, cast(sum(amount_cents) as bigint) as amount_cents
        from (select unnest(blocs, recursive := true) from seat_money)
        group by bloc
    ) as line
)

select
    'explore.json' as path,
    to_json({
        'schema': 'explore/1',
        'filed_thru': (select max(rows_thru) from seat_money),
        'summary_as_of': (select max(as_of) from seat_money),
        'congress': (select max(congress) from current_seats),
        'seats': (
            select list({
                'chamber': chamber, 'seat': seat, 'party': party, 'caucus': caucus, 'name': name,
                'candidate_id': candidate_id, 'individual_itemized_cents': individual_itemized_cents,
                'individual_unitemized_cents': individual_unitemized_cents, 'aipac_earmark_cents': aipac_earmark_cents,
                'committee_contributions_cents': committee_contributions_cents, 'blocs': blocs,
                'current_mark': current_mark, 'career_mark': career_mark
            } order by chamber, seat)
            from seat_money
        ),
        'figures': (select flatten(list(figures order by position)) from chamber_figures)
            || coalesce((select figures from bloc_figures), [])
    }) as body
