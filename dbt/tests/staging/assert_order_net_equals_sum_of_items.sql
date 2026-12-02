select o.order_id
from {{ ref('stg_orders') }} o
join (select order_id, sum(net_amount_cents) as items_net from {{ ref('stg_order_items') }} group by 1) i using (order_id)
where o.merchandise_net_cents != i.items_net
