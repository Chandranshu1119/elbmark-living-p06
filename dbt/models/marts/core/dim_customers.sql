-- One row per customer: attributes, acquisition, latest email consent and lifetime stats over demand orders (EUR).
with orders as (
  select * from {{ ref('fct_orders') }} where is_demand_order
),
latest_consent as (
  select customer_id, email_opt_in
  from {{ ref('stg_customer_consent_events') }}
  qualify row_number() over (partition by customer_id order by occurred_on desc, consent_event_id desc) = 1
),
agg as (
  select
    customer_id,
    count(*) as lifetime_orders,
    min(placed_date) as first_order_date,
    max(placed_date) as last_order_date,
    any_value(if(is_first_order, acquisition_class, null)) as first_order_acquisition_class,
    sum(booked_net_merchandise_eur) as lifetime_booked_net_merchandise_eur,
    sum(net_revenue_eur) as lifetime_net_revenue_eur,
    sum(gross_profit_eur) as lifetime_gross_profit_eur,
    sum(contribution_before_marketing_eur) as lifetime_contribution_before_marketing_eur,
    sum(contribution_after_marketing_eur) as lifetime_contribution_after_marketing_eur,
    countif(has_return) as lifetime_orders_with_return
  from orders
  group by customer_id
)
select
  c.customer_id, c.customer_name, c.country, c.first_seen_on,
  c.preferred_category_id, cat.category_name as preferred_category_name,
  c.initial_channel_id, ch.channel_name as initial_channel_name, ch.channel_class as initial_channel_class,
  lc.email_opt_in as is_email_opted_in,
  coalesce(a.lifetime_orders, 0) as lifetime_orders,
  coalesce(a.lifetime_orders, 0) > 0 as is_buyer,
  coalesce(a.lifetime_orders, 0) > 1 as is_repeat_buyer,
  a.first_order_date, a.last_order_date,
  date_trunc(a.first_order_date, month) as cohort_month,
  a.first_order_acquisition_class,
  coalesce(a.lifetime_booked_net_merchandise_eur, 0) as lifetime_booked_net_merchandise_eur,
  coalesce(a.lifetime_net_revenue_eur, 0) as lifetime_net_revenue_eur,
  coalesce(a.lifetime_gross_profit_eur, 0) as lifetime_gross_profit_eur,
  coalesce(a.lifetime_contribution_before_marketing_eur, 0) as lifetime_contribution_before_marketing_eur,
  coalesce(a.lifetime_contribution_after_marketing_eur, 0) as lifetime_contribution_after_marketing_eur,
  coalesce(a.lifetime_orders_with_return, 0) as lifetime_orders_with_return
from {{ ref('stg_customers') }} c
left join {{ ref('stg_categories') }} cat on cat.category_id = c.preferred_category_id
left join {{ ref('stg_channels') }} ch on ch.channel_id = c.initial_channel_id
left join agg a using (customer_id)
left join latest_consent lc using (customer_id)
