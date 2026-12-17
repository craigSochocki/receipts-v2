{#- One donor across filings, as near as names allow: surname, first given name and five-digit ZIP, letters only,
    with suffixes and titles dropped. Two people who share all three are one donor; a donor who files under two
    ZIPs is two. Null when a filing has no comma-separated name or no full ZIP. -#}
{% macro donor_key(name, zip_code) -%}
    case when {{ name }} like '%,%' and regexp_full_match(left({{ zip_code }}, 5), '\d{5}') then
        regexp_replace(upper(split_part({{ name }}, ',', 1)), '[^A-Z]', '', 'g') || '|'
        || coalesce(list_filter(
            string_split(trim(regexp_replace(upper(split_part({{ name }}, ',', 2)), '[^A-Z ]', ' ', 'g')), ' '),
            lambda part: part <> ''
                and part not in ('JR', 'SR', 'II', 'III', 'IV', 'MD', 'PHD', 'DR', 'MR', 'MRS', 'MS', 'ESQ')
        )[1], '') || '|' || left({{ zip_code }}, 5)
    end
{%- endmacro %}
