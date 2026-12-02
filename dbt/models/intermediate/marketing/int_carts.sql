/*
  One row per cart: contents, value at the list price valid on the day each item was added, and outcome.
  A cart is converted when an order references it, abandoned otherwise (cart value is a list-price estimate;
  the order's booked value includes discounts).
*/
with lines as (
  select
    ci.cart_id,
    count(*) as cart_lines,
    sum(ci.quantity) as units,
    count(distinct ci.product_id) as distinct_products,
    sum(ci.quantity * pc.unit_price_cents) as cart_value_cents,
    min(ci.added_at) as first_added_at,
    max(ci.added_at) as last_added_at
  from {{ ref('stg_cart_items') }} ci
  left join {{ ref('int_product_daily_price_cost') }} pc
    on pc.product_id = ci.product_id and pc.day = ci.added_date
  group by 1
)
select
  c.cart_id, c.session_id, c.customer_id, c.customer_id is not null as is_known_customer,
  c.created_at, c.created_at_local, c.created_date,
  coalesce(l.cart_lines, 0) as cart_lines, coalesce(l.units, 0) as units, coalesce(l.distinct_products, 0) as distinct_products,
  coalesce(l.cart_value_cents, 0) as cart_value_cents,
  l.first_added_at, l.last_added_at,
  o.order_id,
  o.order_id is not null as is_converted,
  o.order_id is null as is_abandoned,
  coalesce(o.is_demand_order, false) as is_demand_converted
from {{ ref('stg_carts') }} c
left join lines l using (cart_id)
left join {{ ref('int_order_economics') }} o using (cart_id)
