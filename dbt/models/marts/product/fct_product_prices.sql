{{ config(partition_by={'field': 'day', 'data_type': 'date', 'granularity': 'month'}, cluster_by=['category_id', 'product_id']) }}
-- One row per product and day: list price and standard landed cost valid that day (EUR). Snapshot: average, do not sum.
select
  product_day_key, product_id, category_id, supplier_id, day, price_id, price_reason, cost_id,
  {{ cents_to_eur('unit_price_cents') }} as list_price_eur,
  {{ cents_to_eur('unit_landed_cost_cents') }} as landed_cost_eur,
  {{ cents_to_eur('unit_margin_cents') }} as unit_margin_eur,
  unit_margin_rate
from {{ ref('int_product_daily_price_cost') }}
