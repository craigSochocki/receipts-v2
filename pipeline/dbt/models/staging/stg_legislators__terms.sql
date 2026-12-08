{#- congress-legislators keeps a member's terms as a list; one row per term here. District 0 is at-large.
    lis_id is the Senate's own member ID, the one its vote files carry; House votes carry the Bioguide ID.
    Members now serving come from the current roster, members who have left from the historical one.
    Both are read with one fixed schema, so a field one roster lacks reads as null. -#}
{%- set roster_columns = {
    'id': 'STRUCT(bioguide VARCHAR, lis VARCHAR, fec VARCHAR[])',
    'name': 'STRUCT(official_full VARCHAR)',
    'terms': 'STRUCT(type VARCHAR, "start" VARCHAR, "end" VARCHAR, state VARCHAR, district INTEGER,'
        ~ ' class INTEGER, party VARCHAR, caucus VARCHAR, how VARCHAR)[]',
} %}
with members as (
    select 'current' as roster, id.bioguide, id.lis, id.fec, name.official_full, terms
    from {{ raw_json('legislators', 'legislators-current.json', roster_columns) }}
    union all
    select 'historical' as roster, id.bioguide, id.lis, id.fec, name.official_full, terms
    from {{ raw_json('legislators', 'legislators-historical.json', roster_columns) }}
),

terms as (
    select
        roster,
        bioguide as bioguide_id,
        lis as lis_id,
        coalesce(fec, []) as fec_candidate_ids,
        official_full as full_name,
        unnest(terms) as term
    from members
)

select
    bioguide_id,
    lis_id,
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
    roster,
    'legislators' as source_file
from terms
