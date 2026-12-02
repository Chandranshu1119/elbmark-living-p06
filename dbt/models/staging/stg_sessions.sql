with src as (
  {{ stg('sessions') }}
)

select
  *,
  timestamp_diff(ended_at, started_at, second) as duration_seconds,
  customer_id is not null as is_known_customer,
  'synthetic' as data_source
from src
