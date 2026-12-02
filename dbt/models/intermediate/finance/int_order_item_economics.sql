/*
  One row per order item: product context, quantities through the lifecycle and ledger-based economics
  (same contribution ladder as int_order_economics; item rows sum exactly to their order). Cents, ledger signs.
*/
with entries as (
  select
    order_item_id,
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
    sum(if(component = 'MARKETING',              amount_cents, 0)) as marketing_cost_cents
  from {{ ref('int_item_ledger_entries') }}
  group by order_item_id
),
shipped as (
  select order_item_id, sum(quantity) as shipped_quantity
  from {{ ref('stg_shipment_items') }}
  group by order_item_id
),
returned as (
  select order_item_id,
    sum(requested_quantity) as return_requested_quantity,
    sum(received_quantity) as returned_quantity,
    sum(restocked_quantity) as restocked_quantity
  from {{ ref('stg_return_items') }}
  group by order_item_id
),
base as (
  select
    i.order_item_id, i.order_id, o.customer_id, o.placed_date, o.status as order_status,
    o.is_demand_order, o.is_cancelled, o.is_pending_payment,
    i.product_id, p.category_id, p.supplier_id, p.brand, p.warehouse_id,
    i.price_id, i.cost_id, i.promotion_id, i.promotion_id is not null as is_promoted,
    i.quantity, i.unit_price_cents, i.discount_cents, i.net_amount_cents as booked_net_cents, i.unit_landed_cost_cents,
    coalesce(s.shipped_quantity, 0) as shipped_quantity,
    coalesce(r.return_requested_quantity, 0) as return_requested_quantity,
    coalesce(r.returned_quantity, 0) as returned_quantity,
    coalesce(r.restocked_quantity, 0) as restocked_quantity,
    coalesce(e.merch_revenue_cents, 0) as merch_revenue_cents,
    coalesce(e.shipping_revenue_cents, 0) as shipping_revenue_cents,
    coalesce(e.return_credit_merch_cents, 0) as return_credit_merch_cents,
    coalesce(e.return_credit_shipping_cents, 0) as return_credit_shipping_cents,
    coalesce(e.product_cogs_cents, 0) as product_cogs_cents,
    coalesce(e.cogs_recovery_cents, 0) as cogs_recovery_cents,
    coalesce(e.supplier_funding_cents, 0) as supplier_funding_cents,
    coalesce(e.fulfillment_cents, 0) as fulfillment_cents,
    coalesce(e.payment_fees_cents, 0) as payment_fees_cents,
    coalesce(e.return_processing_cents, 0) as return_processing_cents,
    coalesce(e.marketing_cost_cents, 0) as marketing_cost_cents
  from {{ ref('stg_order_items') }} i
  join {{ ref('int_order_economics') }} o using (order_id)
  join {{ ref('stg_products') }} p using (product_id)
  left join entries e using (order_item_id)
  left join shipped s using (order_item_id)
  left join returned r using (order_item_id)
)
select
  *,
  merch_revenue_cents + return_credit_merch_cents as net_merch_revenue_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents as net_revenue_cents,
  product_cogs_cents + cogs_recovery_cents + supplier_funding_cents as net_product_cost_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents
    + product_cogs_cents + cogs_recovery_cents + supplier_funding_cents as gross_profit_cents,
  fulfillment_cents + payment_fees_cents + return_processing_cents as order_variable_cost_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents
    + product_cogs_cents + cogs_recovery_cents + supplier_funding_cents
    + fulfillment_cents + payment_fees_cents + return_processing_cents as contribution_before_marketing_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents
    + product_cogs_cents + cogs_recovery_cents + supplier_funding_cents
    + fulfillment_cents + payment_fees_cents + return_processing_cents + marketing_cost_cents as contribution_after_marketing_cents
from base
