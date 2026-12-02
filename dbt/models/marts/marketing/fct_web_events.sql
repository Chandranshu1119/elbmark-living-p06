{{ config(partition_by={'field': 'occurred_date', 'data_type': 'date', 'granularity': 'month'}, cluster_by=['event_name', 'product_id']) }}
-- One row per web event (synthetic events, plus GA4 when enabled).
select * from {{ ref('int_web_events') }}
