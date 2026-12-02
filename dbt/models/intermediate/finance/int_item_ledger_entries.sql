/*
  Every commerce-ledger amount at order-item grain, keeping its date. Three sources:
    ledger_item            ledger rows already tied to an item (merch revenue, COGS, COGS recovery,
                           return credit merch, supplier funding)
    order_cost_allocation  order-wide ledger rows (shipping revenue, fulfillment, payment fees, return
                           processing, return credit shipping) split to items by the source's own allocation
    marketing_allocation   allocated order marketing split to items by ordered net-merchandise weight
                           (scenario_rules ALLOC), largest-remainder method (each item within 1 cent, order exact); dated on the order date
  Amounts are cents with ledger signs (revenue > 0, costs < 0).
*/
with item_ledger as (
  select
    ledger_id as entry_id, ledger_id, occurred_on, order_id, order_item_id, component, amount_cents,
    'ledger_item' as entry_source
  from {{ ref('stg_commerce_ledger') }}
  where order_item_id is not null
),
allocated as (
  select
    a.cost_allocation_id as entry_id, a.ledger_id, l.occurred_on, l.order_id, a.order_item_id, l.component, a.amount_cents,
    'order_cost_allocation' as entry_source
  from {{ ref('stg_order_cost_allocations') }} a
  join {{ ref('stg_commerce_ledger') }} l using (ledger_id)
),
mkt_items as (
  select
    i.order_item_id, i.order_id, o.placed_date,
    -m.marketing_cost_cents as cost_cents,  -- positive for the split
    i.net_amount_cents,
    sum(i.net_amount_cents) over (partition by i.order_id) as order_net_cents,
    count(*) over (partition by i.order_id) as order_items
  from {{ ref('stg_order_items') }} i
  join {{ ref('int_order_marketing') }} m using (order_id)
  join {{ ref('stg_orders') }} o using (order_id)
),
mkt_floor as (
  -- Largest-remainder method: every item gets the rounded-down pro-rata share, then the leftover cents go one
  -- each to the items with the largest fractional remainders. Each item is within 1 cent of its exact share
  -- and the order total is exact.
  select
    *,
    if(order_net_cents > 0, div(cost_cents * net_amount_cents, order_net_cents), div(cost_cents, order_items)) as floor_cents,
    if(order_net_cents > 0, mod(cost_cents * net_amount_cents, order_net_cents), 0) as remainder
  from mkt_items
),
mkt_ranked as (
  select
    *,
    cost_cents - sum(floor_cents) over (partition by order_id) as leftover_cents,
    row_number() over (partition by order_id order by remainder desc, net_amount_cents desc, order_item_id) as remainder_rank
  from mkt_floor
),
mkt as (
  select
    concat('MKT-', order_item_id) as entry_id, cast(null as string) as ledger_id, placed_date as occurred_on,
    order_id, order_item_id, 'MARKETING' as component,
    -(floor_cents + if(remainder_rank <= leftover_cents, 1, 0)) as amount_cents,
    'marketing_allocation' as entry_source
  from mkt_ranked
)
select * from item_ledger
union all select * from allocated
union all select * from mkt
