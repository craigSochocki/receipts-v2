{#- congress-legislators keeps a member's terms as a list; one row per term here. District 0 is at-large. -#}
with members as (
    select
        id.bioguide as bioguide_id,
        coalesce(id.fec, []) as fec_candidate_ids,
        name.official_full as full_name,
        unnest(terms) as term
    from {{ raw_json('legislators', 'legislators-current.json') }}
)

select
    bioguide_id,
    fec_candidate_ids,
    full_name,
    case term.type when 'rep' then 'H' when 'sen' then 'S' end as chamber,
    term.state as state,
    lpad(cast(term.district as varchar), 2, '0') as district,
    cast(term.class as integer) as senate_class,
    term.party as party,
    term.caucus as caucus,
    term.how as how,
    cast(term.start as date) as term_start,
    cast(term."end" as date) as term_end,
    'legislators' as source_file
from members
