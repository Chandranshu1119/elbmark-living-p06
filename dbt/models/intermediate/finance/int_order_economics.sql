{{ config(materialized='table') }}  {#- hub read by 8 models: computed once, not inside every downstream view #}
/*
  One row per order (all statuses) with booked values and ledger-based economics.

  Revenue and costs come from the commerce ledger, so they follow the source's recognition rules:
  merchandise revenue on parcel delivery, shipping on final delivery, no revenue for cancelled or unpaid orders
  (cancelled orders still carry their payment fee). Every amount is integer cents with the ledger sign
  convention (revenue > 0, costs < 0).

  Contribution ladder (excludes payroll, rent, tax: scenario_rules LIMITS):
    net_revenue                     = merch + shipping revenue + return credits
    gross_profit                    = net_revenue + product COGS + COGS recovery + supplier funding
    contribution_before_marketing   = gross_profit + fulfillment + payment fees + return processing
    contribution_after_marketing    = contribution_before_marketing + allocated marketing
*/
with orders as (
  select * from {{ ref('stg_orders') }}
),
payments as (
  select order_id, amount_cents as captured_cents, method as payment_method, captured_on
  from {{ ref('stg_payments') }}
),
ledger as (select * from {{ ref('int_order_ledger') }}),
mkt as (select * from {{ ref('int_order_marketing') }}),
ful as (select * from {{ ref('int_order_fulfillment') }}),
aft as (select * from {{ ref('int_order_after_sales') }}),

joined as (
  select
    o.order_id, o.customer_id, o.session_id, o.cart_id,
    o.placed_at, o.placed_at_local, o.placed_date,
    o.status, o.cancelled_on, o.currency,

    -- status flags
    o.status = 'Pending_payment' as is_pending_payment,
    o.status = 'Cancelled' as is_cancelled,
    p.order_id is not null as is_paid,
    p.order_id is not null and o.status != 'Cancelled' as is_demand_order,
    coalesce(l.merch_revenue_cents, 0) > 0 as has_recognized_revenue,

    -- booked at checkout (what the customer ordered)
    o.merchandise_list_cents, o.discount_cents, o.merchandise_net_cents,
    o.shipping_charge_cents, o.total_cents as booked_total_cents,
    coalesce(p.captured_cents, 0) as captured_cents, p.payment_method, p.captured_on,

    -- ledger components
    coalesce(l.merch_revenue_cents, 0) as merch_revenue_cents,
    coalesce(l.shipping_revenue_cents, 0) as shipping_revenue_cents,
    coalesce(l.return_credit_merch_cents, 0) as return_credit_merch_cents,
    coalesce(l.return_credit_shipping_cents, 0) as return_credit_shipping_cents,
    coalesce(l.product_cogs_cents, 0) as product_cogs_cents,
    coalesce(l.cogs_recovery_cents, 0) as cogs_recovery_cents,
    coalesce(l.supplier_funding_cents, 0) as supplier_funding_cents,
    coalesce(l.fulfillment_cents, 0) as fulfillment_cents,
    coalesce(l.payment_fees_cents, 0) as payment_fees_cents,
    coalesce(l.return_processing_cents, 0) as return_processing_cents,
    coalesce(l.ledger_net_cents, 0) as ledger_net_cents,
    l.first_revenue_on,
    coalesce(m.marketing_cost_cents, 0) as marketing_cost_cents,
    m.allocated_campaign_id, m.acquisition_class,

    -- fulfillment
    coalesce(f.shipment_count, 0) as shipment_count,
    f.first_shipped_on, f.fully_delivered_on, coalesce(f.late_shipments, 0) as late_shipments,

    -- after-sales
    a.return_id, a.return_status, a.return_reason, a.return_requested_on,
    a.return_id is not null as has_return,
    a.refund_type, a.refunded_on, coalesce(a.refunded_cents, 0) as refunded_cents
  from orders o
  left join payments p using (order_id)
  left join ledger l using (order_id)
  left join mkt m using (order_id)
  left join ful f using (order_id)
  left join aft a using (order_id)
)

select
  *,
  merch_revenue_cents + return_credit_merch_cents as net_merch_revenue_cents,
  shipping_revenue_cents + return_credit_shipping_cents as net_shipping_revenue_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents as net_revenue_cents,
  product_cogs_cents + cogs_recovery_cents + supplier_funding_cents as net_product_cost_cents,
  merch_revenue_cents + return_credit_merch_cents + shipping_revenue_cents + return_credit_shipping_cents
    + product_cogs_cents + cogs_recovery_cents + supplier_funding_cents as gross_profit_cents,
  fulfillment_cents + payment_fees_cents + return_processing_cents as order_variable_cost_cents,
  ledger_net_cents as contribution_before_marketing_cents,
  ledger_net_cents + marketing_cost_cents as contribution_after_marketing_cents
from joined
