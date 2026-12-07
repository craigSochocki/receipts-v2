{#- FEC bulk files are pipe-delimited with no header and no quoting: a " inside a name is data.
    Every cycle fetched is read; file_cycle() names the cycle each row came from. -#}
{% macro raw_fec_file(key, file_name, columns) -%}
    read_csv(
        '{{ env_var("RECEIPTS_RAW_DIR") }}/*/{{ key }}/{{ file_name }}',
        delim = '|',
        header = false,
        quote = '',
        escape = '',
        filename = true,
        columns = { {%- for column in columns %}'{{ column }}': 'VARCHAR'{{ "," if not loop.last }}{% endfor -%} }
    )
{%- endmacro %}

{#- The cycle folder a raw_fec_file row was read from: {raw}/2024/pas2/itpas2.txt is 2024. -#}
{% macro file_cycle() -%}
    cast(regexp_extract(filename, '(\d{4})/[^/]+/[^/]+$', 1) as integer)
{%- endmacro %}

{#- Keeps the rows of the cycle this build publishes; older cycles feed the career marks only. -#}
{% macro current_cycle(relation) -%}
    {{ relation }}.cycle = {{ var('cycle') }}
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

{#- columns, when given, fixes the schema instead of guessing it from the file. -#}
{% macro raw_json(key, file_name, columns=none) -%}
    read_json(
        '{{ env_var("RECEIPTS_RAW_DIR") }}/{{ var("cycle") }}/{{ key }}/{{ file_name }}'
        {%- if columns %},
        columns = { {%- for name, type in columns.items() %}'{{ name }}': '{{ type }}'{{ "," if not loop.last }}{% endfor -%} }
        {%- endif %}
    )
{%- endmacro %}

{#- FEC's election codes (P2026, G, R...) in words; the first letter names the election. -#}
{% macro election_kind(code) -%}
    case left({{ code }}, 1)
        when 'P' then 'primary'
        when 'G' then 'general'
        when 'S' then 'special'
        when 'R' then 'runoff'
        when 'C' then 'convention'
        when 'O' then 'other'
    end
{%- endmacro %}
