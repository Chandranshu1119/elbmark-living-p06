/*
  One row per email message: delivery and engagement, the sessions and orders its clicks produced, and the
  recipient's email consent as of the send date (latest consent event on or before sent_on).
  sent_without_opt_in flags any send to a customer not opted in at send time (no consent event yet counts as
  not opted in). Whether a purpose (e.g. Triggered_visit) needs opt-in is a policy decision for the mart.
*/
with ev as (
  select
    message_id,
    countif(event_type = 'Delivered') > 0 as was_delivered_event,
    countif(event_type = 'Opened') > 0 as was_opened,
    countif(event_type = 'Clicked') > 0 as was_clicked,
    min(if(event_type = 'Opened', occurred_at, null)) as first_opened_at,
    min(if(event_type = 'Clicked', occurred_at, null)) as first_clicked_at,
    array_agg(distinct session_id ignore nulls) as click_session_ids
  from {{ ref('stg_email_events') }}
  group by message_id
),
click_orders as (
  select e.message_id, count(distinct o.order_id) as orders, sum(o.merchandise_net_cents) as booked_merchandise_net_cents,
         sum(o.net_revenue_cents) as net_revenue_cents
  from {{ ref('stg_email_events') }} e
  join {{ ref('int_order_economics') }} o using (session_id)
  where e.event_type = 'Clicked' and o.is_demand_order
  group by 1
),
consent_at_send as (
  select m.message_id, c.email_opt_in
  from {{ ref('stg_email_messages') }} m
  join {{ ref('stg_customer_consent_events') }} c
    on c.customer_id = m.customer_id and c.occurred_on <= m.sent_on
  qualify row_number() over (partition by m.message_id order by c.occurred_on desc, c.consent_event_id desc) = 1
)
select
  m.message_id, m.customer_id, m.campaign_id, m.assignment_id, m.promotion_id,
  m.message_purpose, m.sent_on, m.delivery_status,
  m.delivery_status = 'Delivered' as is_delivered,
  coalesce(ev.was_opened, false) as was_opened,
  coalesce(ev.was_clicked, false) as was_clicked,
  ev.first_opened_at, ev.first_clicked_at,
  coalesce(array_length(ev.click_session_ids), 0) as click_sessions,
  coalesce(co.orders, 0) as click_orders,
  coalesce(co.booked_merchandise_net_cents, 0) as click_booked_merchandise_net_cents,
  coalesce(co.net_revenue_cents, 0) as click_net_revenue_cents,
  cs.email_opt_in as opted_in_at_send,
  coalesce(cs.email_opt_in, false) = false as sent_without_opt_in
from {{ ref('stg_email_messages') }} m
left join ev using (message_id)
left join click_orders co using (message_id)
left join consent_at_send cs using (message_id)
