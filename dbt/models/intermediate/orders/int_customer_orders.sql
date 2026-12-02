/*
  Demand orders (paid, not cancelled) in customer sequence: order number, first vs repeat, gaps between
  orders and the acquisition cohort. One row per demand order.
*/
with o as (
  select order_id, customer_id, placed_at, placed_date, acquisition_class,
         merchandise_net_cents, net_revenue_cents, contribution_after_marketing_cents
  from {{ ref('int_order_economics') }}
  where is_demand_order
),
seq as (
  select
    *,
    row_number() over (partition by customer_id order by placed_at, order_id) as customer_order_number,
    lag(placed_date) over (partition by customer_id order by placed_at, order_id) as previous_order_date,
    min(placed_date) over (partition by customer_id) as first_order_date
  from o
)
select
  s.order_id, s.customer_id, s.placed_at, s.placed_date,
  s.customer_order_number,
  s.customer_order_number = 1 as is_first_order,
  s.previous_order_date,
  date_diff(s.placed_date, s.previous_order_date, day) as days_since_previous_order,
  s.first_order_date,
  date_trunc(s.first_order_date, month) as cohort_month,
  date_diff(date_trunc(s.placed_date, month), date_trunc(s.first_order_date, month), month) as months_since_first_order,
  c.initial_channel_id as customer_initial_channel_id,
  s.acquisition_class,
  s.merchandise_net_cents, s.net_revenue_cents, s.contribution_after_marketing_cents
from seq s
join {{ ref('stg_customers') }} c using (customer_id)
