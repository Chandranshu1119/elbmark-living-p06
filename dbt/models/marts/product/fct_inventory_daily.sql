{{ config(
    partition_by={'field': 'day', 'data_type': 'date', 'granularity': 'month'},
    cluster_by=['category_id', 'product_id']
) }}
-- One row per product, warehouse and day. Stock levels and value are snapshots: do not sum across days.
select
  inventory_day_id, product_id, warehouse_id, category_id, supplier_id, day,
  opening_units, receipt_units, shipped_units, restocked_units, closing_units,
  {{ cents_to_eur('unit_landed_cost_cents') }} as unit_landed_cost_eur,
  {{ cents_to_eur('closing_stock_value_cents') }} as closing_stock_value_eur,
  is_stockout, is_below_reorder_point, avg_daily_shipped_units, days_of_cover
from {{ ref('int_inventory_daily') }}
