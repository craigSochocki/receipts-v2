{#- The day the build reads the roster for: RECEIPTS_AS_OF (YYYY-MM-DD) when set, so tests can pin a date,
    otherwise today. -#}
{% macro as_of() -%}
    coalesce(try_cast(nullif('{{ env_var("RECEIPTS_AS_OF", "") }}', '') as date), current_date)
{%- endmacro %}
