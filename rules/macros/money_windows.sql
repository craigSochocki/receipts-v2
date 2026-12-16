{#- The CTEs Craig's clean rule reads a member's money through, shared so every rule that counts money
    in the same window counts it the same way. Each macro renders CTEs to place after a with. -#}

{#- members, and windows: one row per member, Congress, window ('current' from the election that won the
    term, 'career' for every cycle loaded) and FEC candidate ID. Needs current_cycle set by the caller. -#}
{% macro money_windows(current_cycle) %}
seats_held as (
    select seats.*, {{ as_of() }} as today
    from {{ ref('seats') }} as seats
    where seats.candidate_id is not null
),

roster_terms as (
    select
        seats_held.congress,
        seats_held.candidate_id,
        terms.fec_candidate_ids,
        terms.term_start
    from seats_held
    join {{ ref('stg_legislators__terms') }} as terms
        on terms.bioguide_id = seats_held.bioguide_id
        and terms.chamber = seats_held.chamber
        and terms.state = seats_held.state
        and terms.term_start <= case seats_held.congress
            when 119 then least(seats_held.today, date '2027-01-02') else seats_held.today end
    where seats_held.basis in ('sworn', 'carried_over')
    qualify row_number() over (partition by seats_held.congress, seats_held.candidate_id order by terms.term_start desc) = 1
),

members as (
    -- A term's money starts with the election that won it, held in the even year it starts or the year before.
    -- A winner not yet sworn in was elected this cycle.
    select
        seats_held.congress,
        seats_held.candidate_id,
        coalesce(
            (select list(distinct fec_id) from (
                select unnest(terms.fec_candidate_ids) as fec_id
                from {{ ref('stg_legislators__terms') }} as terms
                where terms.bioguide_id = seats_held.bioguide_id
            )),
            [seats_held.candidate_id]
        ) as fec_ids,
        coalesce(
            year(roster_terms.term_start) - year(roster_terms.term_start) % 2, {{ current_cycle }}
        ) as first_cycle
    from seats_held
    left join roster_terms using (congress, candidate_id)
),

windows as (
    select congress, candidate_id, 'current' as mark_kind, (first_cycle - 1) || '-' || {{ current_cycle }} as years,
        first_cycle, unnest(fec_ids) as fec_id
    from members
    union all
    select congress, candidate_id, 'career', 'career', 0, unnest(fec_ids)
    from members
)
{% endmacro %}

{#- committee_candidates: which candidate a campaign committee raised for, cycle by cycle. -#}
{% macro committee_candidates() %}
committee_candidates as (
    -- Which candidate a campaign committee raised for, cycle by cycle.
    select distinct committee_id, candidate_id, cycle
    from {{ ref('stg_fec__committees') }}
    where candidate_id is not null and committee_type in ('H', 'S', 'P')
    union
    select committee_id, candidate_id, cycle
    from {{ ref('stg_fec__linkages') }}
    where designation <> 'J'
)
{% endmacro %}

{#- ballots and strongest_opponents: whom spending against a candidate helps. -#}
{% macro strongest_opponents() %}
ballots as (
    select race_id, ballot_name, candidate_id, votes from {{ ref('race_results') }}
),

strongest_opponents as (
    -- results.benefit's rule: spending against a candidate helps the other candidate with the most votes in
    -- that race. Only this cycle's general election results are loaded, so only that spending is credited.
    select target.candidate_id as target_id, opponent.candidate_id as credited_id
    from ballots as target
    join ballots as opponent on opponent.race_id = target.race_id and opponent.ballot_name <> target.ballot_name
    where target.candidate_id is not null
    qualify row_number() over (
        partition by target.race_id, target.candidate_id
        order by opponent.votes desc, coalesce(opponent.candidate_id, '') desc
    ) = 1
)
{% endmacro %}
