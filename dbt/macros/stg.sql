{#
  Standard staging select for one raw table (1:1 with the source, no joins, no business logic).

  - Explicit column list, read from the source at compile time (no SELECT *).
  - Options come from the source metadata (_sources.yml, config.meta.staging) and can be overridden by arguments:
      renames: {raw_column: new_name}; booleans: raw 0/1 INT64 flags to BOOL;
      json_columns: JSON text to the JSON type (SAFE: invalid JSON becomes NULL);
      null_if: {raw_column: sentinel} for text that means "no value" (e.g. 'None').
  - TIMESTAMP columns: the raw values are Berlin wall-clock time stored as if UTC (all orders/sessions fall
    between 09:00 and 19:59 "UTC"). They are re-interpreted in var('local_timezone') and emitted as
        <col>        true UTC instant
        <col>_local  DATETIME, local wall-clock time (use this for hour-of-day analysis)
        <base>_date  DATE in local time, where <base> is <col> without a trailing '_at'
  - Money stays as exact integer cents (see p06 rule MONEY); convert to EUR in marts only.
#}
{% macro stg(table_name, renames=none, booleans=none, json_columns=none, null_if=none) -%}
  {%- set rel = source('p06_raw', table_name) -%}
  {%- set tz = var('local_timezone') -%}
  {%- if execute -%}
    {%- set meta = stg_meta(table_name) -%}
    {%- set renames = renames if renames is not none else meta.get('renames', {}) -%}
    {%- set booleans = booleans if booleans is not none else meta.get('booleans', []) -%}
    {%- set json_columns = json_columns if json_columns is not none else meta.get('json_columns', []) -%}
    {%- set null_if = null_if if null_if is not none else meta.get('null_if', {}) -%}
    {%- set cols = adapter.get_columns_in_relation(rel) -%}
  {%- else -%}
    {%- set cols = [] -%}
  {%- endif -%}
  {%- set out = [] -%}
  {%- for c in cols -%}
    {%- set name = renames.get(c.name, c.name) -%}
    {%- if c.data_type | upper == 'TIMESTAMP' -%}
      {%- set base = name[:-3] if name.endswith('_at') else name -%}
      {%- do out.append("timestamp(datetime(`" ~ c.name ~ "`), '" ~ tz ~ "') as `" ~ name ~ "`") -%}
      {%- do out.append("datetime(`" ~ c.name ~ "`) as `" ~ name ~ "_local`") -%}
      {%- do out.append("date(datetime(`" ~ c.name ~ "`)) as `" ~ base ~ "_date`") -%}
    {%- elif c.name in booleans -%}
      {%- do out.append("cast(`" ~ c.name ~ "` as bool) as `" ~ name ~ "`") -%}
    {%- elif c.name in json_columns -%}
      {%- do out.append("safe.parse_json(`" ~ c.name ~ "`) as `" ~ name ~ "`") -%}
    {%- elif c.name in null_if -%}
      {%- do out.append("nullif(`" ~ c.name ~ "`, '" ~ null_if[c.name] ~ "') as `" ~ name ~ "`") -%}
    {%- elif name != c.name -%}
      {%- do out.append("`" ~ c.name ~ "` as `" ~ name ~ "`") -%}
    {%- else -%}
      {%- do out.append("`" ~ c.name ~ "`") -%}
    {%- endif -%}
  {%- endfor -%}
select
  {{ out | join(",\n  ") if out else "1 as placeholder" }}
from {{ rel }}
{%- endmacro %}


{# Staging metadata of a p06_raw table: config.meta.staging in _sources.yml ({} when absent). #}
{% macro stg_meta(table_name) -%}
  {%- for node in graph.sources.values() if node.source_name == 'p06_raw' and node.name == table_name -%}
    {%- set m = (node.config.meta if node.config and node.config.meta else node.meta) or {} -%}
    {%- do return(m.get('staging', {})) -%}
  {%- endfor -%}
  {%- do return({}) -%}
{%- endmacro %}
