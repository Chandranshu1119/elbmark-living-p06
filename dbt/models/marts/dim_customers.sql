-- One row per customer. Order stats count demand orders only (paid and not cancelled); money in EUR.
with orders as (
  select * from {{ ref('fct_orders') }}
  where is_demand_order
),
latest_consent as (
  select customer_id, email_opt_in
  from {{ ref('stg_customer_consent_events') }}
  qualify row_number() over (partition by customer_id order by occurred_on desc, consent_event_id desc) = 1
),
agg as (
  select
    customer_id,
    count(*) as order_count,
    min(placed_date) as first_order_date,
    max(placed_date) as last_order_date,
    sum(merchandise_net_eur) as booked_merchandise_net_eur,
    sum(net_revenue_eur) as net_revenue_eur,
    sum(gross_profit_eur) as gross_profit_eur,
    sum(contribution_before_marketing_eur) as contribution_before_marketing_eur,
    sum(contribution_after_marketing_eur) as contribution_after_marketing_eur,
    countif(has_return) as orders_with_return
  from orders
  group by customer_id
)
select
  c.customer_id,
  c.customer_name,
  c.country,
  c.first_seen_on,
  c.preferred_category_id,
  c.initial_channel_id,
  lc.email_opt_in as is_email_opted_in,
  coalesce(a.order_count, 0) as order_count,
  coalesce(a.order_count, 0) > 0 as is_buyer,
  coalesce(a.order_count, 0) > 1 as is_repeat_buyer,
  a.first_order_date,
  a.last_order_date,
  coalesce(a.booked_merchandise_net_eur, 0) as booked_merchandise_net_eur,
  coalesce(a.net_revenue_eur, 0) as net_revenue_eur,
  coalesce(a.gross_profit_eur, 0) as gross_profit_eur,
  coalesce(a.contribution_before_marketing_eur, 0) as contribution_before_marketing_eur,
  coalesce(a.contribution_after_marketing_eur, 0) as contribution_after_marketing_eur,
  coalesce(a.orders_with_return, 0) as orders_with_return
from {{ ref('stg_customers') }} c
left join agg a using (customer_id)
left join latest_consent lc using (customer_id)
