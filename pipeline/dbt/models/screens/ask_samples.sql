-- The ask box's sample questions: ask-samples.json, shaped like model.screens.AskSamplesScreen. Each
-- query in the seed runs here as written, on views named and filtered like the ask box's D1 views
-- (pipeline/model/d1.py), so the query shown under a sample is the one that made its rows and Share
-- can rerun it on D1. Answering them nightly costs no AI call (live-layer plan, Task 10).
-- depends_on: {{ ref('ask_sample_questions') }}
{%- set views = {
    'candidates': none,
    'committees': none,
    'contributions': "donor_kind <> 'individual'",
    'candidate_totals': none,
    'donor_blocs': none,
    'candidate_bloc_money': none,
    'outside_spending': none,
    'race_results': none,
    'seats': none,
    'member_marks': none,
    'employer_gifts': none,
    'amendments': none,
    'bills': none,
    'bill_details': none,
    'roll_calls': none,
    'votes': none,
    'member_funding': none,
    'member_scored_procedural_votes': none,
} %}
{%- set samples = [] %}
{%- if execute %}
    {%- set samples = run_query(
        "select position, question, query from " ~ ref('ask_sample_questions') ~ " order by position"
    ).rows %}
{%- endif %}

with
{%- for name, where in views.items() %}
ask_{{ name }} as (
    select * from {{ ref(name) }}{% if where %} where {{ where }}{% endif %}
),
{%- endfor %}

answers as (
{%- for sample in samples %}
    {% if not loop.first %}union all{% endif %}
    select
        {{ sample[0] }} as position,
        '{{ sample[1] | replace("'", "''") }}' as question,
        '{{ sample[2] | replace("'", "''") }}' as query,
        (
            select coalesce(to_json(array_agg(row_json order by row_number)), '[]'::json)
            from (
                select to_json(answer) as row_json, row_number() over () as row_number
                from ({{ sample[2] }}) as answer
            )
        ) as rows_json
{%- endfor %}
)

select
    'ask-samples.json' as path,
    json_object(
        'schema', 'ask-samples/1',
        'filed_thru', (select max(rows_thru) from ask_candidate_totals),
        'samples', to_json(array_agg(
            json_object(
                'question', question,
                'query', query,
                'columns', coalesce(json_keys(rows_json, '$[0]'), []::varchar[]),
                'rows', rows_json
            )
            order by position
        ))
    )::varchar as body
from answers
