-- Largest-remainder split: every item's marketing share is within 1 cent of its exact pro-rata share.
with it as (
  select i.order_item_id, i.order_id, i.net_amount_cents,
         sum(i.net_amount_cents) over (partition by i.order_id) as order_net
  from {{ ref('stg_order_items') }} i
),
mk as (select order_id, -marketing_cost_cents as cost from {{ ref('int_order_marketing') }}),
e as (select order_item_id, -sum(amount_cents) as allocated from {{ ref('int_item_ledger_entries') }}
      where component = 'MARKETING' group by 1)
select it.order_item_id, e.allocated, mk.cost * it.net_amount_cents / it.order_net as exact_share
from it join mk using (order_id) join e using (order_item_id)
where it.order_net > 0 and abs(e.allocated - mk.cost * it.net_amount_cents / it.order_net) >= 1
