{#- Committees that pass donors' gifts on as their own checks. Democracy Engine's own gifts to candidates are
    "aggregated earmarked donations" on its filings (Stelson's $18,719.31 of May 21, 2026, image 202606189870800745),
    so they count as donors' money passed on, never the conduit's own (Craig, Dec 17, 2026: "Name it, show bloc split"). -#}
{% macro conduit_committee_ids() -%}
    (select committee_id from {{ ref('named_committees') }} where key = 'democracy_engine')
{%- endmacro %}
