select p.payment_id
from {{ ref('stg_payments') }} p
join {{ ref('stg_orders') }} o using (order_id)
where p.amount_cents != o.total_cents
