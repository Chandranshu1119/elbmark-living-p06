{# Use the custom schema as-is: p06_staging, p06_marts (no target-schema prefix) #}
{% macro generate_schema_name(custom_schema_name, node) -%}
  {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}p06_{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
