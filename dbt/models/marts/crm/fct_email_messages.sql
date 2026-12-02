{{ config(partition_by={'field': 'sent_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per email message: delivery, engagement, orders from click sessions (EUR) and opt-in at send time.
-- Triggered_visit messages are only logged when clicked, so their open/click rates are not comparable.
select
  message_id, customer_id, campaign_id, assignment_id, promotion_id, message_purpose, sent_on,
  delivery_status, is_delivered, was_opened, was_clicked, first_opened_at, first_clicked_at,
  click_sessions, click_orders,
  {{ cents_to_eur('click_booked_merchandise_net_cents') }} as click_booked_net_merchandise_eur,
  {{ cents_to_eur('click_net_revenue_cents') }} as click_net_revenue_eur,
  opted_in_at_send, sent_without_opt_in
from {{ ref('int_email_messages') }}
