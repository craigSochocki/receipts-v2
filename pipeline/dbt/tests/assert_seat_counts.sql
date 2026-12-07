-- Publish-blocking check: each Congress has 435 House seats and two senators per state (plan choice 10),
-- no seat twice, no member in two seats, and no member serving in a seat the grid lacks. A seat the grid
-- lacks means the seeds no longer match the roster: an apportionment change or a misread Senate class.
-- Delegates serve outside the grid's states and are left out (choice 11).
{%- set grid_states = "(select state from " ~ ref('house_seats') ~ ")" %}
with chambers as (
    select congress, 'House has ' || count(*) || ' seats' as problem
    from {{ ref('seats') }}
    where chamber = 'H'
    group by congress
    having count(*) != 435
    union all
    select congress, state || ' has ' || count(*) || ' senators'
    from {{ ref('seats') }}
    where chamber = 'S'
    group by congress, state
    having count(*) != 2
),

seats_twice as (
    select congress, chamber || ' ' || state || ' ' || coalesce(district, cast(senate_class as varchar)) || ' twice'
    from {{ ref('seats') }}
    group by congress, chamber, state, district, senate_class
    having count(*) > 1
),

members_twice as (
    select congress, bioguide_id || ' holds ' || count(*) || ' seats'
    from {{ ref('seats') }}
    where bioguide_id is not null
    group by congress, bioguide_id
    having count(*) > 1
),

outside_the_grid as (
    select 119, terms.bioguide_id || ' serves in ' || terms.state || ' ' || coalesce(terms.district, 'class ' || terms.senate_class)
    from {{ ref('stg_legislators__terms') }} as terms
    where terms.roster = 'current'
        and terms.term_start <= {{ as_of() }} and terms.term_end > {{ as_of() }}
        and terms.state in {{ grid_states }}
        and not exists (
            select 1
            from {{ ref('seats') }} as seats
            where seats.chamber = terms.chamber
                and seats.state = terms.state
                and seats.district is not distinct from case terms.chamber when 'H' then terms.district end
                and seats.senate_class is not distinct from case terms.chamber when 'S' then terms.senate_class end
        )
)

select * from chambers
union all select * from seats_twice
union all select * from members_twice
union all select * from outside_the_grid
