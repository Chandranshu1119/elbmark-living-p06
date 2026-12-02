-- One row per B2B order (EUR, costs positive). B2B is reported separately from B2C.
select
  order_id, quote_id, opportunity_id, account_id, account_name, sector, region,
  ordered_on, captured_on, shipped_on, delivered_on, cancelled_on, returned_on, refunded_on,
  fulfillment_status, payment_status, return_status, scenario_case, currency, is_cancelled,
  order_lines, ordered_units, fulfilled_units, cancelled_units, returned_units, restocked_units,
  {{ cents_to_eur('ordered_net_cents') }} as ordered_net_merchandise_eur,
  {{ cents_to_eur('delivered_net_cents') }} as delivered_net_merchandise_eur,
  {{ cents_to_eur('net_revenue_cents') }} as net_revenue_eur,
  {{ cents_to_eur('-product_cost_cents') }} as net_product_cost_eur,
  {{ cents_to_eur('-fulfillment_cents') }} as fulfillment_cost_eur,
  {{ cents_to_eur('-payment_fee_cents') }} as payment_fee_eur,
  {{ cents_to_eur('-return_processing_cents') }} as return_processing_cost_eur,
  {{ cents_to_eur('contribution_cents') }} as contribution_eur,
  {{ cents_to_eur('cash_refund_cents') }} as cash_refund_eur,
  {{ cents_to_eur('cancellation_refund_cents') }} as cancellation_refund_eur
from {{ ref('int_b2b_order_economics') }}
