{% for rule in receipts_rules.bloc_rules() %}
select donor_committee_id, bloc, rule from {{ ref(rule) }}
{% if not loop.last %}union all{% endif %}
{% endfor %}
