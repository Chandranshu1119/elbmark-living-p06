-- Daily time spine for the dbt Semantic Layer (MetricFlow). Covers the data window plus the budget horizon.
{{ config(materialized='table') }}
select d as date_day
from unnest(generate_date_array(date '2023-01-01', date '2027-12-31')) as d
