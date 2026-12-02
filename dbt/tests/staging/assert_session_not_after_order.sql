-- A session that produced an order must start before the order is placed.
select o.order_id
from {{ ref('stg_orders') }} o
join {{ ref('stg_sessions') }} s using (session_id)
where s.started_at > o.placed_at
