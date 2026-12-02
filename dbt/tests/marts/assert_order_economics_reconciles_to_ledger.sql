-- All ledger amounts (order rows + campaign spend) must equal the order-level ledger components plus allocated marketing.
with ledger as (select sum(amount_cents) as total from {{ ref('stg_commerce_ledger') }}),
econ as (select sum(ledger_net_cents + marketing_cost_cents) as total from {{ ref('int_order_economics') }})
select ledger.total as ledger_total, econ.total as econ_total
from ledger, econ
where ledger.total != econ.total
