with items as (
  select
    order_id,
    sum(quantity) as units,
    sum(quantity * unit_landed_cost_cents) as landed_cost_cents
  from {{ ref('stg_order_items') }}
  group by order_id
),
pay as (
  select order_id, sum(amount_cents) as captured_cents, sum(processing_fee_cents) as processing_fee_cents
  from {{ ref('stg_payments') }}
  group by order_id
),
ref as (
  select order_id, sum(total_cents) as refunded_cents
  from {{ ref('stg_refunds') }}
  group by order_id
)
select
  o.order_id,
  o.customer_id,
  o.session_id,
  o.placed_at,
  date(o.placed_at) as placed_date,
  o.status,
  o.currency,
  o.merchandise_list_cents,
  o.discount_cents,
  o.merchandise_net_cents,
  o.shipping_charge_cents,
  o.total_cents,
  coalesce(i.units, 0) as units,
  coalesce(i.landed_cost_cents, 0) as landed_cost_cents,
  coalesce(p.captured_cents, 0) as captured_cents,
  coalesce(p.processing_fee_cents, 0) as processing_fee_cents,
  coalesce(r.refunded_cents, 0) as refunded_cents,
  o.merchandise_net_cents - coalesce(i.landed_cost_cents, 0) as gross_margin_cents
from {{ ref('stg_orders') }} o
left join items i using (order_id)
left join pay p using (order_id)
left join ref r using (order_id)
