select c.customer_id
from {{ ref('stg_customers') }} c
join (select customer_id, min(placed_date) as first_order_date from {{ ref('stg_orders') }} group by 1) o using (customer_id)
where c.first_seen_on > o.first_order_date
