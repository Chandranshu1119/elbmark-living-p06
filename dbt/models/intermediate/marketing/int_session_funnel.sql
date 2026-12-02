/*
  One row per session with funnel steps reached (from web events), the order it produced (one order per
  session in the source), channel context and whether it came from an email click.
  Server-side order_confirmed events have no session; the order link uses orders.session_id instead.
*/
with ev as (
  select
    session_id,
    count(*) as events,
    countif(event_name = 'view_item') as view_item_events,
    countif(event_name = 'add_to_cart') as add_to_cart_events,
    countif(event_name = 'begin_checkout') as begin_checkout_events,
    countif(event_name = 'payment_failed') as payment_failed_events,
    countif(event_name = 'order_confirmed') as order_confirmed_events
  from {{ ref('stg_web_events_synthetic') }}
  where session_id is not null
  group by session_id
),
email_clicks as (
  select session_id, any_value(message_id) as email_message_id
  from {{ ref('stg_email_events') }}
  where event_type = 'Clicked' and session_id is not null
  group by session_id
),
orders as (
  select session_id, order_id, is_demand_order, merchandise_net_cents, net_revenue_cents, contribution_after_marketing_cents
  from {{ ref('int_order_economics') }}
)
select
  s.session_id, s.customer_id, s.anonymous_visitor_id, s.identity_mode, s.is_known_customer,
  s.started_at, s.started_at_local, s.started_date, s.duration_seconds,
  s.device, s.landing_page,
  s.campaign_id, c.channel_id, ch.channel_class,
  ec.email_message_id, ec.session_id is not null as is_email_click_session,
  coalesce(ev.events, 0) as events,
  coalesce(ev.view_item_events, 0) > 0 as reached_view_item,
  coalesce(ev.add_to_cart_events, 0) > 0 as reached_add_to_cart,
  coalesce(ev.begin_checkout_events, 0) > 0 as reached_begin_checkout,
  coalesce(ev.payment_failed_events, 0) > 0 as had_payment_failure,
  o.order_id is not null as placed_order,
  coalesce(o.is_demand_order, false) as converted,
  o.order_id,
  coalesce(o.merchandise_net_cents, 0) as booked_merchandise_net_cents,
  coalesce(o.net_revenue_cents, 0) as net_revenue_cents,
  coalesce(o.contribution_after_marketing_cents, 0) as contribution_after_marketing_cents
from {{ ref('stg_sessions') }} s
left join {{ ref('stg_campaigns') }} c using (campaign_id)
left join {{ ref('stg_channels') }} ch on ch.channel_id = c.channel_id
left join ev using (session_id)
left join email_clicks ec using (session_id)
left join orders o using (session_id)
