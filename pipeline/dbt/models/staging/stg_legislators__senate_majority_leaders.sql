{#- congress-legislators lists the leadership posts a member has held, with dates; one row here per stretch as Senate
    majority leader. A post still held has no end date. The assistant leader's title is a different one. -#}
{%- set roster_columns = {
    'id': 'STRUCT(bioguide VARCHAR)',
    'leadership_roles': 'STRUCT(title VARCHAR, chamber VARCHAR, "start" VARCHAR, "end" VARCHAR)[]',
} %}
with roles as (
    select id.bioguide as bioguide_id, unnest(leadership_roles) as role
    from {{ raw_json('legislators', 'legislators-current.json', roster_columns) }}
    union all
    select id.bioguide, unnest(leadership_roles)
    from {{ raw_json('legislators', 'legislators-historical.json', roster_columns) }}
)

select
    bioguide_id,
    cast(role.start as date) as started_on,
    cast(role."end" as date) as ended_on
from roles
where role.title = 'Senate Majority Leader'
