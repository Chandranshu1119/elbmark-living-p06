select event_id, customer_id, occurred_at, occurred_date_berlin, transaction_id, capture_channel
from {{ ref('stg_web_events_synthetic') }}
where event_name = 'order_confirmed' and session_id is null
