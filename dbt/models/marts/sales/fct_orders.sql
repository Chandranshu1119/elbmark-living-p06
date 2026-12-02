{{ config(
    partition_by={'field': 'placed_date', 'data_type': 'date', 'granularity': 'month'},
    cluster_by=['customer_id', 'status']
) }}
/*
  One row per B2C order, all statuses. EUR.
  - booked_*: what the customer ordered at checkout (demand view).
  - P&L columns: ledger-based (merchandise recognized on delivery, shipping on final delivery, net of return
    credits). Costs are positive amounts; see macro pnl_eur_columns for the ladder.
  - is_demand_order = paid and not cancelled. Use it for order counts and AOV.
*/
with units as (
  select order_id, sum(quantity) as units from {{ ref('stg_order_items') }} group by 1
),
seq as (
  select order_id, customer_order_number, is_first_order, days_since_previous_order, cohort_month
  from {{ ref('int_customer_orders') }}
)
select
  e.order_id, e.customer_id, e.session_id,
  e.placed_at, e.placed_at_local, e.placed_date, date_trunc(e.placed_date, month) as placed_month,
  e.status, e.currency,
  e.is_pending_payment, e.is_cancelled, e.is_paid, e.is_demand_order, e.has_recognized_revenue, e.has_return,
  e.payment_method, e.captured_on, e.first_revenue_on, e.cancelled_on,
  e.shipment_count, e.first_shipped_on, e.fully_delivered_on, e.late_shipments,
  e.return_status, e.return_reason, e.refund_type, e.refunded_on,
  e.allocated_campaign_id as checkout_campaign_id, e.acquisition_class,
  co.customer_order_number, coalesce(co.is_first_order, false) as is_first_order,
  co.days_since_previous_order, co.cohort_month,
  coalesce(u.units, 0) as units,
  {{ cents_to_eur('e.merchandise_list_cents') }} as merchandise_list_eur,
  {{ cents_to_eur('e.discount_cents') }} as discount_eur,
  {{ cents_to_eur('e.merchandise_net_cents') }} as booked_net_merchandise_eur,
  {{ cents_to_eur('e.shipping_charge_cents') }} as shipping_charge_eur,
  {{ cents_to_eur('e.booked_total_cents') }} as booked_total_eur,
  {{ cents_to_eur('e.captured_cents') }} as captured_eur,
  {{ cents_to_eur('e.refunded_cents') }} as refunded_eur,
  {{ pnl_eur_columns() }}
from {{ ref('int_order_economics') }} e
left join seq co using (order_id)
left join units u using (order_id)
