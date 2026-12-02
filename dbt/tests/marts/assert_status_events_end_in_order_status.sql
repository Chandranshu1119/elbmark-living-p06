-- The last lifecycle status of each order equals fct_orders.status, except Return_requested that later
-- moved on; checked as: latest status event must be a status the order actually holds.
with last_event as (
  select order_id, status
  from {{ ref('fct_order_status_events') }}
  qualify row_number() over (partition by order_id order by status_sequence desc) = 1
)
select l.order_id, l.status, o.status
from last_event l join {{ ref('fct_orders') }} o using (order_id)
where l.status != o.status
