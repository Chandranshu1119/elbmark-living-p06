-- One row per credit note issued for a received return. EUR, positive amounts.
-- Reconciles to fct_orders.merchandise_returns_eur / shipping_returns_eur (tests/marts/assert_return_credits_reconcile_to_orders.sql).
with credits as (
  select * from {{ ref('stg_return_credits') }}
),
returns as (
  select return_id, order_id, requested_on, received_on, reason from {{ ref('stg_returns') }}
),
orders as (
  select order_id, customer_id from {{ ref('stg_orders') }}
)
select
  credits.credit_id,
  credits.return_id,
  returns.order_id,
  orders.customer_id,
  credits.issued_on,
  returns.requested_on as return_requested_on,
  returns.received_on as return_received_on,
  date_diff(credits.issued_on, returns.received_on, day) as days_received_to_credit,
  returns.reason as return_reason,
  {{ cents_to_eur('credits.merchandise_cents') }} as merchandise_credit_eur,
  {{ cents_to_eur('credits.shipping_cents') }} as shipping_credit_eur,
  {{ cents_to_eur('credits.total_cents') }} as total_credit_eur
from credits
inner join returns on credits.return_id = returns.return_id
inner join orders on returns.order_id = orders.order_id
