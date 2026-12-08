{#- Hides who is speaking from the reviewer (challengers and polls plan, Task 1): each name in the
    pipe-separated redact list becomes [the speaker], a party-state tag such as (R-TX) is dropped,
    and party words become [party]. A funder's name is kept: funders have no party. -#}
{% macro redact(text, redact_list) -%}
    regexp_replace(
        regexp_replace(
            case
                when coalesce(trim({{ redact_list }}), '') = '' then {{ text }}
                else regexp_replace(
                    {{ text }},
                    '\b(' || array_to_string(
                        list_transform(
                            list_filter(string_split({{ redact_list }}, '|'), lambda name: trim(name) <> ''),
                            lambda name: regexp_replace(trim(name), '([.^$|?*+()\[\]{}\\])', '\\\1', 'g')
                        ),
                        '|'
                    ) || ')\b',
                    '[the speaker]',
                    'gi'
                )
            end,
            '\s*\([RDI]-[A-Z]{2}(-\d{1,2}|-AL)?\)', '', 'g'
        ),
        '\b(Republicans?|Democrats?|Democratic|GOP)\b', '[party]', 'g'
    )
{%- endmacro %}
