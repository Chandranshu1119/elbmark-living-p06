{# Exact conversion from integer cents to EUR (NUMERIC keeps 2 decimals without float rounding). #}
{% macro cents_to_eur(col) -%}
  cast({{ col }} as numeric) / 100
{%- endmacro %}
