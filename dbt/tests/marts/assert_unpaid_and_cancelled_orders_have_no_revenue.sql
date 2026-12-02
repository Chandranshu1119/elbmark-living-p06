select order_id, status, net_revenue_eur
from {{ ref('fct_orders') }}
where (is_pending_payment or is_cancelled) and net_revenue_eur != 0
