-- Order status history with sequence and time since the previous status and since placement.
select
  e.status_event_id, e.order_id, e.occurred_on, e.status, e.reason,
  row_number() over (partition by e.order_id order by e.occurred_on, e.status_event_id) as status_sequence,
  lag(e.status) over (partition by e.order_id order by e.occurred_on, e.status_event_id) as previous_status,
  date_diff(e.occurred_on, lag(e.occurred_on) over (partition by e.order_id order by e.occurred_on, e.status_event_id), day)
    as days_since_previous_status,
  date_diff(e.occurred_on, o.placed_date, day) as days_since_placed
from {{ ref('stg_order_status_events') }} e
join {{ ref('stg_orders') }} o using (order_id)
