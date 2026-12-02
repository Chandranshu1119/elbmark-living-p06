{{ config(partition_by={'field': 'requested_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per returned order item. EUR. return_processing cost is per return (order level) and lives in fct_orders.
select
  return_item_id, return_id, order_id, order_item_id, customer_id,
  product_id, category_id, supplier_id,
  return_status, return_reason, is_refunded,
  placed_date, requested_on, received_on, days_order_to_request,
  condition, is_resellable,
  ordered_quantity, requested_quantity, received_quantity, restocked_quantity, refunded_quantity,
  {{ cents_to_eur('refund_due_cents') }} as refund_due_eur,
  {{ cents_to_eur('refunded_cents') }} as refunded_eur,
  {{ cents_to_eur('recoverable_cost_cents') }} as recoverable_cost_eur,
  {{ cents_to_eur('-supplier_funding_reversed_cents') }} as supplier_funding_reversed_eur
from {{ ref('int_return_items') }}
