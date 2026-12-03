{{ config(enabled = var('ga4_dataset', none) is not none) }}
-- GA4 export events in the shared web-event schema used by stg_web_events_synthetic.
-- GA4 timestamps are true UTC (microseconds); local time/date use var('local_timezone').
-- Daily tables only (events_YYYYMMDD); intraday tables are excluded.
with src as (
  select
    e.*,
    farm_fingerprint(to_json_string(e)) as event_fingerprint
  from {{ source('ga4', 'events') }} e
  where regexp_contains(_table_suffix, r'^\d{8}$')
  -- GA4 exports can contain exact duplicate rows; keep one so event_id is unique
  qualify row_number() over (partition by event_fingerprint) = 1
)

select
  cast(event_fingerprint as string) as event_id,
  if(ga_session_id is null, null, concat(user_pseudo_id, '.', cast(ga_session_id as string))) as session_id,
  user_id as customer_id,
  timestamp_micros(event_timestamp) as occurred_at,
  datetime(timestamp_micros(event_timestamp), '{{ var("local_timezone") }}') as occurred_at_local,
  date(timestamp_micros(event_timestamp), '{{ var("local_timezone") }}') as occurred_date,
  case event_name when 'purchase' then 'order_confirmed' else event_name end as event_name,
  items[safe_offset(0)].item_id as product_id,
  cast(null as string) as cart_id,
  nullif(ecommerce.transaction_id, '(not set)') as transaction_id,
  (select sum(i.quantity) from unnest(items) i) as quantity,
  'ga4_web' as capture_channel,
  false as is_server_side,
  ga_session_id is not null as has_session,
  'ga4' as data_source,
  user_pseudo_id,
  event_name as ga4_event_name
from (
  select
    *,
    (select value.int_value from unnest(event_params) where key = 'ga_session_id') as ga_session_id
  from src
)
