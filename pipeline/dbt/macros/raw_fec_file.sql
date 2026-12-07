{#- FEC bulk files are pipe-delimited with no header and no quoting: a " inside a name is data. -#}
{% macro raw_fec_file(key, file_name, columns) -%}
    read_csv(
        '{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/{{ key }}/{{ file_name }}',
        delim = '|',
        header = false,
        quote = '',
        escape = '',
        columns = { {%- for column in columns %}'{{ column }}': 'VARCHAR'{{ "," if not loop.last }}{% endfor -%} }
    )
{%- endmacro %}

{% macro raw_fec_csv(key, file_name) -%}
    read_csv(
        '{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/{{ key }}/{{ file_name }}',
        header = true,
        all_varchar = true
    )
{%- endmacro %}

{% macro to_cents(amount) -%}
    cast(cast(nullif({{ amount }}, '') as decimal(14, 2)) * 100 as bigint)
{%- endmacro %}

{% macro to_date(raw, format) -%}
    cast(strptime(nullif({{ raw }}, ''), '{{ format }}') as date)
{%- endmacro %}

{% macro raw_json(key, file_name) -%}
    read_json('{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/{{ key }}/{{ file_name }}')
{%- endmacro %}
