{{ config(partition_by={'field': 'occurred_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per order status change: the order lifecycle (Placed -> Paid -> Delivered -> Return_requested -> ...).
select * from {{ ref('int_order_status_events') }}
