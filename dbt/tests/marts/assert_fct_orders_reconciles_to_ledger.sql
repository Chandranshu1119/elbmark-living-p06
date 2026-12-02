-- Mart P&L (EUR) equals the full commerce ledger (cents) to the cent.
with l as (
  select
    sum(if(component in ('MERCH_REVENUE', 'SHIPPING_REVENUE', 'RETURN_CREDIT_MERCH', 'RETURN_CREDIT_SHIPPING'), amount_cents, 0)) as revenue,
    sum(if(component = 'MARKETING', -amount_cents, 0)) as marketing,
    sum(amount_cents) as everything
  from {{ ref('stg_commerce_ledger') }}
),
f as (
  select sum(net_revenue_eur) * 100 as revenue, sum(marketing_cost_eur) * 100 as marketing,
         sum(contribution_after_marketing_eur) * 100 as everything
  from {{ ref('fct_orders') }}
)
select * from l, f
where l.revenue != f.revenue or l.marketing != f.marketing or l.everything != f.everything
