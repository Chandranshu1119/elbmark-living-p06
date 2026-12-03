-- One row per B2B commercial event (quote, reservation, payment, dispatch, delivery, return, cost), in stream order.
-- amount_eur is positive; its meaning depends on event_type (NULL for non-monetary events).
select
  event_id,
  event_sequence,
  event_type,
  occurred_at,
  occurred_at_local,
  occurred_date,
  account_id,
  opportunity_id,
  quote_id,
  order_id,
  order_line_id,
  product_id,
  warehouse_id,
  quantity,
  restocked_quantity,
  {{ cents_to_eur('amount_cents') }} as amount_eur,
  amount_cents is not null as is_monetary,
  source_id
from {{ ref('stg_b2b_commercial_events') }}
