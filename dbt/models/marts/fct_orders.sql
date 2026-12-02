-- One row per order (all statuses). Amounts in EUR. Revenue and costs are ledger-based (recognized on delivery);
-- booked_* columns show what was ordered at checkout. Filter is_demand_order for demand KPIs.
{%- set eur = [
  'merchandise_list', 'discount', 'merchandise_net', 'shipping_charge', 'booked_total', 'captured', 'refunded',
  'net_merch_revenue', 'net_shipping_revenue', 'net_revenue', 'net_product_cost', 'gross_profit',
  'fulfillment', 'payment_fees', 'return_processing', 'order_variable_cost',
  'contribution_before_marketing', 'marketing_cost', 'contribution_after_marketing'
] %}
select
  order_id, customer_id, session_id,
  placed_at, placed_at_local, placed_date,
  date_trunc(placed_date, month) as placed_month,
  status, currency,
  is_pending_payment, is_cancelled, is_paid, is_demand_order, has_recognized_revenue, has_return,
  payment_method, captured_on, first_revenue_on, cancelled_on,
  shipment_count, first_shipped_on, fully_delivered_on, late_shipments,
  return_status, return_reason, refund_type, refunded_on,
  allocated_campaign_id, acquisition_class,
  {%- for c in eur %}
  {{ cents_to_eur(c ~ '_cents') }} as {{ c }}_eur{{ ',' if not loop.last }}
  {%- endfor %}
from {{ ref('int_order_economics') }}
