select
  session_date_berlin as session_date,
  device,
  count(*) as sessions,
  countif(is_known_customer) as known_sessions,
  avg(duration_seconds) as avg_duration_seconds
from {{ ref('stg_sessions') }}
group by 1, 2
