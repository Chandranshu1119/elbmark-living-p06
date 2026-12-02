{{ config(
    partition_by={'field': 'placed_date', 'data_type': 'date', 'granularity': 'month'},
    cluster_by=['category_id', 'product_id']
) }}
-- One row per B2C order item. EUR, same P&L ladder as fct_orders (items sum exactly to their order).
select
  order_item_id, order_id, customer_id, placed_date, date_trunc(placed_date, month) as placed_month,
  order_status, is_demand_order, is_cancelled, is_pending_payment,
  product_id, category_id, supplier_id, brand, warehouse_id, promotion_id, is_promoted,
  quantity, shipped_quantity, return_requested_quantity, returned_quantity, restocked_quantity,
  {{ cents_to_eur('unit_price_cents') }} as unit_price_eur,
  {{ cents_to_eur('unit_landed_cost_cents') }} as unit_landed_cost_eur,
  {{ cents_to_eur('discount_cents') }} as discount_eur,
  {{ cents_to_eur('booked_net_cents') }} as booked_net_merchandise_eur,
  {{ pnl_eur_columns() }}
from {{ ref('int_order_item_economics') }}
