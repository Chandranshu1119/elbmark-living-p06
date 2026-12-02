-- Web events in the shared web-event schema (GA4-compatible names), built on the 1:1 staging model.
select
  event_id, session_id, customer_id,
  occurred_at, occurred_at_local, occurred_date,
  event_type as event_name,
  product_id, cart_id,
  order_id as transaction_id,
  quantity,
  source as capture_channel,
  source = 'server' as is_server_side,
  session_id is not null as has_session,
  'synthetic' as data_source
from {{ ref('stg_web_events') }}
