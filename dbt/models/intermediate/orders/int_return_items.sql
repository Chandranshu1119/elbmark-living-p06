/*
  One row per returned order item: return lifecycle, quantities, refund and the supplier-funding reversal.
  condition is NULL while the item has not been received/inspected. Cents, source signs (refund amounts positive).
*/
with refunded as (
  select f.return_id, ri.order_item_id, sum(ri.quantity) as refunded_quantity, sum(ri.amount_cents) as refunded_cents
  from {{ ref('stg_refund_items') }} ri
  join {{ ref('stg_refunds') }} f using (refund_id)
  where f.return_id is not null
  group by 1, 2
),
funding_reversal as (
  select return_item_id, sum(amount_cents) as supplier_funding_reversed_cents  -- negative
  from {{ ref('stg_supplier_funding') }}
  where event_type = 'Reversed'
  group by 1
)
select
  ri.return_item_id, ri.return_id, r.order_id, ri.order_item_id,
  oi.product_id, p.category_id, p.supplier_id, o.customer_id,
  r.status as return_status, r.reason as return_reason,
  o.placed_date, r.requested_on, r.received_on,
  date_diff(r.requested_on, o.placed_date, day) as days_order_to_request,
  ri.condition, ri.condition = 'Resellable' as is_resellable,
  oi.quantity as ordered_quantity,
  ri.requested_quantity, ri.received_quantity, ri.restocked_quantity,
  ri.refund_due_cents, ri.recoverable_cost_cents,
  coalesce(rf.refunded_quantity, 0) as refunded_quantity,
  coalesce(rf.refunded_cents, 0) as refunded_cents,
  coalesce(fr.supplier_funding_reversed_cents, 0) as supplier_funding_reversed_cents,
  r.status = 'Refunded' as is_refunded,
  r.processing_cost_cents as return_processing_cost_cents_order_level  -- per return, repeated per item; do not sum
from {{ ref('stg_return_items') }} ri
join {{ ref('stg_returns') }} r using (return_id)
join {{ ref('stg_order_items') }} oi using (order_item_id)
join {{ ref('stg_orders') }} o on o.order_id = r.order_id
join {{ ref('stg_products') }} p on p.product_id = oi.product_id
left join refunded rf on rf.return_id = ri.return_id and rf.order_item_id = ri.order_item_id
left join funding_reversal fr using (return_item_id)
