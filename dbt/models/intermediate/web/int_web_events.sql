-- All web events in one schema: synthetic events, plus GA4 export events when var ga4_dataset is set.
{%- set cols = 'event_id, session_id, customer_id, occurred_at, occurred_at_local, occurred_date, event_name, product_id, cart_id, transaction_id, quantity, capture_channel, is_server_side, has_session, data_source' %}
select {{ cols }} from {{ ref('stg_web_events_synthetic') }}
{%- if var('ga4_dataset', none) is not none %}
union all
select {{ cols }} from {{ ref('stg_ga4_events') }}
{%- endif %}
