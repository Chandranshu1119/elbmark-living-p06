select
  event_id, session_id, customer_id, occurred_at,
  date(occurred_at, 'Europe/Berlin') as occurred_date_berlin,
  event_type as event_name, product_id, cart_id, order_id as transaction_id, quantity,
  source as capture_channel, source = 'server' as is_server_side,
  session_id is not null as has_session, 'synthetic' as data_source
from {{ source('p06_raw', 'web_events') }}
