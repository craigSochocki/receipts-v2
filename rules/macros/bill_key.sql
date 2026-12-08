{#- A printed bill number as a bill key, 119-hr-8481, the same rule as schedule.house.bill_key:
    spaces and dots dropped, then one bill type and a number. Anything else is null. -#}
{% macro bill_key(congress, printed) -%}
    case
        when regexp_matches(upper(regexp_replace({{ printed }}, '[\s.]', '', 'g')),
                            '^(HR|HRES|HJRES|HCONRES|S|SRES|SJRES|SCONRES)[0-9]+$')
        then {{ congress }}::varchar || '-'
            || lower(regexp_extract(upper(regexp_replace({{ printed }}, '[\s.]', '', 'g')), '^([A-Z]+)', 1)) || '-'
            || regexp_extract(regexp_replace({{ printed }}, '[\s.]', '', 'g'), '([0-9]+)$', 1)::integer::varchar
    end
{%- endmacro %}
