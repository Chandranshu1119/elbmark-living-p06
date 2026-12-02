{#
  Standard staging select for one raw table (1:1 with the source, no joins, no business logic).

  - Explicit column list, read from the source at compile time (no SELECT *).
  - renames: {raw_column: new_name} for columns whose raw name is unusable.
  - TIMESTAMP columns: the raw values are Berlin wall-clock time stored as if UTC (all orders/sessions fall
    between 09:00 and 19:59 "UTC"). They are re-interpreted in var('local_timezone') and emitted as
        <col>        true UTC instant
        <col>_local  DATETIME, local wall-clock time (use this for hour-of-day analysis)
        <base>_date  DATE in local time, where <base> is <col> without a trailing '_at'
  - Money stays as exact integer cents (see p06 rule MONEY); convert to EUR in marts only.
#}
{% macro stg(table_name, renames={}) -%}
  {%- set rel = source('p06_raw', table_name) -%}
  {%- set tz = var('local_timezone') -%}
  {%- if execute -%}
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
