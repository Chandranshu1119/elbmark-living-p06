-- Business rule: every order except Pending_payment has a captured payment.
select o.order_id
from {{ ref('stg_orders') }} o
left join (select distinct order_id from {{ ref('stg_payments') }}) p using (order_id)
where p.order_id is null and o.status != 'Pending_payment'
