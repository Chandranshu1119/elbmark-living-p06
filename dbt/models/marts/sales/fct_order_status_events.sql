{{ config(partition_by={'field': 'occurred_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per order status change: the order lifecycle (Placed -> Paid -> Delivered -> Return_requested -> ...).
select
  status_event_id, order_id, occurred_on, status, reason,
  status_sequence, previous_status, days_since_previous_status, days_since_placed
from {{ ref('int_order_status_events') }}
