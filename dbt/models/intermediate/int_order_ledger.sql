-- Commerce ledger pivoted to one row per order. Signs come from the ledger: revenue > 0, costs < 0.
-- MARKETING ledger rows have no order_id (campaign spend); order-level marketing comes from int_order_marketing.
select
  order_id,
  sum(if(component = 'MERCH_REVENUE',          amount_cents, 0)) as merch_revenue_cents,
  sum(if(component = 'SHIPPING_REVENUE',       amount_cents, 0)) as shipping_revenue_cents,
  sum(if(component = 'RETURN_CREDIT_MERCH',    amount_cents, 0)) as return_credit_merch_cents,
  sum(if(component = 'RETURN_CREDIT_SHIPPING', amount_cents, 0)) as return_credit_shipping_cents,
  sum(if(component = 'PRODUCT_COGS',           amount_cents, 0)) as product_cogs_cents,
  sum(if(component = 'COGS_RECOVERY',          amount_cents, 0)) as cogs_recovery_cents,
  sum(if(component = 'SUPPLIER_FUNDING',       amount_cents, 0)) as supplier_funding_cents,
  sum(if(component = 'FULFILLMENT',            amount_cents, 0)) as fulfillment_cents,
  sum(if(component = 'PAYMENT_FEES',           amount_cents, 0)) as payment_fees_cents,
  sum(if(component = 'RETURN_PROCESSING',      amount_cents, 0)) as return_processing_cents,
  sum(amount_cents) as ledger_net_cents,
  min(if(component = 'MERCH_REVENUE', occurred_on, null)) as first_revenue_on,
  count(*) as ledger_entries
from {{ ref('stg_commerce_ledger') }}
where order_id is not null
group by order_id
