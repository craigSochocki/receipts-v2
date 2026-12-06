{#- Every bloc rule model in models/blocs/, by name. dbt needs the list when it parses, before
    tags can be read, so a new rule is added here too; a test fails if one is missing. -#}
{% macro bloc_rules() %}
    {{ return(['aipac', 'corporate_pac']) }}
{% endmacro %}
