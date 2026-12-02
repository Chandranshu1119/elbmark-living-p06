/*
  One row per B2B order with line rollups and contribution. B2B is kept separate from B2C revenue.
  Amounts in the B2B source are positive; here they follow the ledger sign convention (revenue > 0, costs < 0).
    net_revenue    = delivered net merchandise - return credits + shipping - shipping credits
    product_cost   = -(landed cost x fulfilled units) + landed cost x restocked units
    contribution   = net_revenue + product_cost - fulfillment - payment fee - return processing
  Delivered net, fees, fulfillment, return credits and processing reconcile to b2b_commercial_events.
*/
with lines as (
  select
    order_id,
    count(*) as order_lines,
    sum(quantity) as ordered_units,
    sum(fulfilled_quantity) as fulfilled_units,
    sum(cancelled_quantity) as cancelled_units,
    sum(returned_quantity) as returned_units,
    sum(restocked_quantity) as restocked_units,
    sum(net_amount_cents) as ordered_net_cents,
    sum(delivered_net_amount_cents) as delivered_net_cents,
    sum(return_credit_cents) as return_credit_cents,
    sum(unit_landed_cost_cents * fulfilled_quantity) as fulfilled_landed_cost_cents,
    sum(unit_landed_cost_cents * restocked_quantity) as restocked_landed_cost_cents
  from {{ ref('stg_b2b_order_lines') }}
  group by order_id
)
select
  o.order_id, o.quote_id, q.opportunity_id, o.account_id, a.account_name, a.sector, a.region,
  o.ordered_on, o.captured_on, o.shipped_on, o.delivered_on, o.cancelled_on, o.returned_on, o.refunded_on,
  o.fulfillment_status, o.payment_status, o.return_status, o.scenario_case, o.currency,
  o.cancelled_on is not null as is_cancelled,
  l.order_lines, l.ordered_units, l.fulfilled_units, l.cancelled_units, l.returned_units, l.restocked_units,
  l.ordered_net_cents, l.delivered_net_cents,
  l.delivered_net_cents - l.return_credit_cents + o.shipping_cents - o.shipping_credit_cents as net_revenue_cents,
  -l.fulfilled_landed_cost_cents + l.restocked_landed_cost_cents as product_cost_cents,
  -o.fulfillment_cents as fulfillment_cents,
  -o.payment_fee_cents as payment_fee_cents,
  -o.return_processing_cents as return_processing_cents,
  l.delivered_net_cents - l.return_credit_cents + o.shipping_cents - o.shipping_credit_cents
    - l.fulfilled_landed_cost_cents + l.restocked_landed_cost_cents
    - o.fulfillment_cents - o.payment_fee_cents - o.return_processing_cents as contribution_cents,
  o.cash_refund_cents, o.cancellation_refund_cents
from {{ ref('stg_b2b_orders') }} o
join lines l using (order_id)
join {{ ref('stg_b2b_accounts') }} a using (account_id)
left join {{ ref('stg_b2b_quotes') }} q using (quote_id)
