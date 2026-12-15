{#- Money as a summary sentence says it: $2.1 million from a million up, the nearest thousand from $100,000 up, whole
    dollars below, so a gift of $12,500 never reads as $13,000. The chip under the sentence shows the exact figure from the filings. -#}
{% macro prose_money(cents) -%}
    case
        when {{ cents }} >= 100000000 then '$' || printf('%.1f', {{ cents }} / 100000000.0) || ' million'
        when {{ cents }} >= 10000000 then '$' || format('{:,}', cast(round({{ cents }} / 100000.0) * 1000 as bigint))
        else '$' || format('{:,}', cast(round({{ cents }} / 100.0) as bigint))
    end
{%- endmacro %}

{% macro exact_money(cents) -%}
    '$' || format('{:,}', cast(floor({{ cents }} / 100) as bigint))
        || case when {{ cents }} % 100 = 0 then '' else '.' || lpad(cast({{ cents }} % 100 as varchar), 2, '0') end
{%- endmacro %}
