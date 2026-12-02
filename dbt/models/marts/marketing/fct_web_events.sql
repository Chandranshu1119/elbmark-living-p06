{{ config(partition_by={'field': 'occurred_date', 'data_type': 'date', 'granularity': 'month'}, cluster_by=['event_name', 'product_id']) }}
-- One row per web event (synthetic events, plus GA4 when enabled).
select
  event_id, session_id, customer_id, occurred_at, occurred_at_local, occurred_date, event_name,
  product_id, cart_id, transaction_id, quantity, capture_channel, is_server_side, has_session, data_source
from {{ ref('int_web_events') }}
