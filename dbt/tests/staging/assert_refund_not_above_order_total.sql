select r.refund_id
from {{ ref('stg_refunds') }} r
join {{ ref('stg_orders') }} o using (order_id)
where r.total_cents > o.total_cents
