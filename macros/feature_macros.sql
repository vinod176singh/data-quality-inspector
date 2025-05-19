{% macro generate_feature_vector(table_name, columns) %}
    select
    {% for col in columns %}
        {{ col }},
    {% endfor %}
    from {{ ref(table_name) }}
{% endmacro %}
