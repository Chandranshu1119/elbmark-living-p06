-- Credit notes per order equal the return deductions in fct_orders (merchandise and shipping, to the cent).
with credits as (
  select order_id, sum(merchandise_credit_eur) as merch, sum(shipping_credit_eur) as ship
  from {{ ref('fct_return_credits') }} group by 1
),
orders as (
  select order_id, merchandise_returns_eur as merch, shipping_returns_eur as ship
  from {{ ref('fct_orders') }} where merchandise_returns_eur != 0 or shipping_returns_eur != 0
)
select coalesce(c.order_id, o.order_id) as order_id, c.merch, o.merch, c.ship, o.ship
from credits c full join orders o on c.order_id = o.order_id
where coalesce(c.merch, 0) != coalesce(o.merch, 0) or coalesce(c.ship, 0) != coalesce(o.ship, 0)
