select
  session_id, customer_id, anonymous_visitor_id, campaign_id, started_at, ended_at,
  date(started_at) as session_date_utc,
  date(started_at, 'Europe/Berlin') as session_date_berlin,
  timestamp_diff(ended_at, started_at, second) as duration_seconds,
  device, landing_page, identity_mode,
  customer_id is not null as is_known_customer,
  'synthetic' as data_source
from {{ source('p06_raw', 'sessions') }}
