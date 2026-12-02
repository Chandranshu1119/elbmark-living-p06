-- Net revenue in the mart (EUR) must equal ledger revenue components (cents) exactly.
with ledger as (
  select sum(amount_cents) as cents from {{ ref('stg_commerce_ledger') }}
  where component in ('MERCH_REVENUE', 'SHIPPING_REVENUE', 'RETURN_CREDIT_MERCH', 'RETURN_CREDIT_SHIPPING')
),
mart as (select sum(net_revenue_eur) * 100 as cents from {{ ref('fct_orders') }})
select ledger.cents as ledger_cents, mart.cents as mart_cents
from ledger, mart
where ledger.cents != mart.cents
