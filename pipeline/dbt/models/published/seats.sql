-- Every House and Senate seat in the 119th and 120th Congresses, and who holds or has won it.
-- The 119th is whoever served on as_of, or on January 2, 2027 once that has passed. Until the 120th is sworn
-- in on January 3, its seats come from Call the Map's winners, and senators whose terms run on carry over.
-- A special election's winner sworn in before January 3 counts in the 120th only (plan choice 10).
-- Delegates have no seat in the grid and are left out (choice 11).
{%- set sworn_in = "date '2027-01-03'" %}
{%- set seat_id = "state || '-' || case chamber when 'H' then district else 'S' || senate_class end" %}
with dates as (
    select today, least(today, {{ sworn_in }} - 1) as last_day_of_119th
    from (select {{ as_of() }} as today)
),

grid as (
    select *, {{ seat_id }} as seat_id
    from (
        select 'H' as chamber, state, lpad(cast(seat as varchar), 2, '0') as district, null::integer as senate_class
        from {{ ref('house_seats') }}, range(1, seats + 1) as seat_numbers(seat)
        where seats > 1
        union all
        select 'H', state, '00', null from {{ ref('house_seats') }} where seats = 1
        union all
        select 'S', state, null, senate_class from {{ ref('senate_classes') }}
    )
),

terms as (
    select *, {{ seat_id }} as seat_id from {{ ref('stg_legislators__terms') }}
),

serving_on_last_day as (
    -- The term each seat's holder was serving on the 119th's last day, or on as_of before then.
    select terms.*
    from terms
    cross join dates
    where terms.term_start <= dates.last_day_of_119th and terms.term_end > dates.last_day_of_119th
    qualify row_number() over (partition by seat_id order by term_start desc) = 1
),

before_special as (
    -- A special election's winner sworn in early sits in the 120th; the 119th keeps who held the seat before.
    select earlier.*
    from serving_on_last_day as special
    join terms as earlier on earlier.seat_id = special.seat_id and earlier.term_start < special.term_start
    where special.how = 'special-election' and special.term_end > {{ sworn_in }}
    qualify row_number() over (partition by earlier.seat_id order by earlier.term_start desc) = 1
),

holders_119 as (
    select * from before_special
    union all by name
    select * from serving_on_last_day where seat_id not in (select seat_id from before_special)
),

candidate_ids as (
    -- A member's FEC ID for the chamber they serve in, the one filed this cycle when they have several.
    select bioguide_id, left(fec_id, 1) as chamber, fec_id as candidate_id
    from (
        select bioguide_id, unnest(fec_candidate_ids) as fec_id, generate_subscripts(fec_candidate_ids, 1) as listed
        from (select distinct bioguide_id, fec_candidate_ids from terms)
    ) as ids
    left join (
        select candidate_id, true as filed_this_cycle
        from {{ ref('stg_fec__candidates') }} as candidates
        where {{ current_cycle('candidates') }}
    ) as filed on filed.candidate_id = ids.fec_id
    qualify row_number() over (
        partition by bioguide_id, left(fec_id, 1) order by filed_this_cycle nulls last, listed desc
    ) = 1
),

members_by_candidate as (
    -- Only an FEC ID listed under one member names that member.
    select candidate_id, any_value(bioguide_id) as bioguide_id
    from (select distinct bioguide_id, unnest(fec_candidate_ids) as candidate_id from terms)
    group by candidate_id
    having count(*) = 1
),

seated_119 as (
    select
        119 as congress,
        grid.chamber,
        grid.state,
        grid.district,
        grid.senate_class,
        holders.bioguide_id,
        candidate_ids.candidate_id,
        holders.full_name as name,
        holders.party,
        holders.caucus,
        case when holders.bioguide_id is null then 'vacant' else 'sworn' end as basis,
        null as reason,
        null as race_id
    from grid
    left join holders_119 as holders using (seat_id)
    left join candidate_ids on candidate_ids.bioguide_id = holders.bioguide_id and candidate_ids.chamber = grid.chamber
),

carried_over as (
    -- Senators serving on the 119th's last day whose terms run past it, special winners included.
    select
        120 as congress,
        grid.chamber,
        grid.state,
        grid.district,
        grid.senate_class,
        serving.bioguide_id,
        candidate_ids.candidate_id,
        serving.full_name as name,
        serving.party,
        serving.caucus,
        'carried_over' as basis,
        null as reason,
        null as race_id,
        grid.seat_id
    from grid
    join serving_on_last_day as serving using (seat_id)
    left join candidate_ids on candidate_ids.bioguide_id = serving.bioguide_id and candidate_ids.chamber = grid.chamber
    where serving.term_end > {{ sworn_in }}
),

open_seats as (
    select
        *,
        case chamber
            when 'S' then 'SEN-' || state
            else state || '-' || case district when '00' then 'AL' else district end
        end as seat_race_id,
        -- A state's open Senate seats share one race id, so two open at once can't be told apart.
        chamber = 'S' and count(*) over (partition by chamber, state) > 1 as shares_its_race
    from grid
    where seat_id not in (select seat_id from carried_over)
),

races as (
    select
        race_id,
        any_value(status) as status,
        any_value(nullif(reason, '')) as reason,
        max(ballot_name) filter (where outcome = 'won') as winner_name,
        max(party) filter (where outcome = 'won') as winner_party,
        max(candidate_id) filter (where outcome = 'won') as winner_candidate_id,
        count(*) filter (where outcome = 'won') = 1 as has_one_winner
    from {{ ref('race_results') }}
    group by race_id
),

won_120 as (
    select
        open_seats.*,
        races.*,
        not open_seats.shares_its_race and coalesce(races.has_one_winner, false) as decided
    from open_seats
    left join races on races.race_id = open_seats.seat_race_id
),

seated_120_before_sworn_in as (
    select * exclude (seat_id) from carried_over
    union all by name
    select
        120 as congress,
        won.chamber,
        won.state,
        won.district,
        won.senate_class,
        case when won.decided then members.bioguide_id end as bioguide_id,
        case when won.decided then won.winner_candidate_id end as candidate_id,
        case when won.decided then won.winner_name end as name,
        case when won.decided then coalesce(party_names.party, won.winner_party) end as party,
        null as caucus,
        case
            when not won.decided then 'not_decided'
            when won.status = 'final' then 'certified'
            else 'called'
        end as basis,
        case
            when won.decided then null
            when won.shares_its_race then 'two seats open, one race'
            when won.race_id is null then 'no result yet'
            else coalesce(won.reason, 'still counting')
        end as reason,
        won.race_id
    from won_120 as won
    left join members_by_candidate as members on members.candidate_id = won.winner_candidate_id
    left join {{ ref('party_names') }} as party_names on party_names.code = won.winner_party
),

seated_120_after_sworn_in as (
    -- From January 3 the roster lists the 120th's members, sworn.
    select
        120 as congress,
        grid.chamber,
        grid.state,
        grid.district,
        grid.senate_class,
        serving.bioguide_id,
        candidate_ids.candidate_id,
        serving.full_name as name,
        serving.party,
        serving.caucus,
        case when serving.bioguide_id is null then 'vacant' else 'sworn' end as basis,
        null as reason,
        null as race_id
    from grid
    left join (
        select terms.*
        from terms
        cross join dates
        where terms.term_start <= dates.today and terms.term_end > dates.today
        qualify row_number() over (partition by seat_id order by term_start desc) = 1
    ) as serving using (seat_id)
    left join candidate_ids on candidate_ids.bioguide_id = serving.bioguide_id and candidate_ids.chamber = grid.chamber
),

seats as (
    select * from seated_119
    union all by name
    select * from seated_120_before_sworn_in where (select today from dates) < {{ sworn_in }}
    union all by name
    select * from seated_120_after_sworn_in where (select today from dates) >= {{ sworn_in }}
)

select
    cast(congress as bigint) as congress,
    chamber,
    state,
    district,
    cast(senate_class as bigint) as senate_class,
    bioguide_id,
    candidate_id,
    name,
    party,
    cast(caucus as varchar) as caucus,
    basis,
    cast(reason as varchar) as reason,
    cast(race_id as varchar) as race_id
from seats
order by congress, chamber, state, district, senate_class
