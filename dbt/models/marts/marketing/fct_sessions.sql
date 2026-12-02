{{ config(
    partition_by={'field': 'started_date', 'data_type': 'date', 'granularity': 'month'},
    cluster_by=['channel_id', 'device']
) }}
-- One row per web session: funnel steps, conversion and the value of the order it produced (EUR).
select
  session_id, customer_id, anonymous_visitor_id, identity_mode, is_known_customer,
  started_at, started_at_local, started_date, duration_seconds, device, landing_page,
  campaign_id, coalesce(channel_id, 'NONE') as channel_id, channel_class,
  is_email_click_session, email_message_id,
  events, reached_view_item, reached_add_to_cart, reached_begin_checkout, had_payment_failure,
  placed_order, converted, order_id,
  {{ cents_to_eur('booked_merchandise_net_cents') }} as booked_net_merchandise_eur,
  {{ cents_to_eur('net_revenue_cents') }} as net_revenue_eur,
  {{ cents_to_eur('contribution_after_marketing_cents') }} as contribution_after_marketing_eur
from {{ ref('int_session_funnel') }}
