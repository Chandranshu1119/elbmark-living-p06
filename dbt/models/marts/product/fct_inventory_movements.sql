{{ config(partition_by={'field': 'occurred_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per stock movement (receipt, shipment, return restock); quantity_delta is signed (+ in, - out).
select
  m.movement_id, m.product_id, p.category_id, m.warehouse_id, m.occurred_on, m.movement_type,
  m.quantity_delta, greatest(m.quantity_delta, 0) as units_in, greatest(-m.quantity_delta, 0) as units_out,
  m.source_type, m.source_id
from {{ ref('stg_inventory_movements') }} m
join {{ ref('stg_products') }} p using (product_id)
