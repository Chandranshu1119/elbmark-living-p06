select
  c.customer_id,
  c.customer_name,
  c.country,
  c.first_seen_on,
  c.preferred_category_id,
  c.initial_channel_id,
  count(o.order_id) as order_count,
  min(o.placed_date) as first_order_date,
  max(o.placed_date) as last_order_date,
  coalesce(sum(o.total_cents), 0) as lifetime_revenue_cents,
  coalesce(sum(o.refunded_cents), 0) as lifetime_refunded_cents
from {{ ref('stg_customers') }} c
left join {{ ref('fct_orders') }} o using (customer_id)
group by 1, 2, 3, 4, 5, 6
