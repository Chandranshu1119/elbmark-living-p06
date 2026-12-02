-- All web events in one schema: synthetic events, plus GA4 export events when var ga4_dataset is set.
select * from {{ ref('stg_web_events_synthetic') }}
{%- if var('ga4_dataset', none) is not none %}
union all
select * except (user_pseudo_id, ga4_event_name) from {{ ref('stg_ga4_events') }}
{%- endif %}
