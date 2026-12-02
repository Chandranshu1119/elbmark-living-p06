-- Returns and refunds at order grain. Business rule (scenario_rules RETURNS): at most one RMA per order;
-- staging data has at most one refund per order. Grain is enforced by unique tests on order_id.
with returns as (
  select
    order_id,
    any_value(return_id) as return_id,
    any_value(status) as return_status,
    any_value(reason) as return_reason,
    min(requested_on) as return_requested_on,
    count(*) as return_count
  from {{ ref('stg_returns') }}
  group by order_id
),
refunds as (
  select
    order_id,
    any_value(refund_type) as refund_type,
    min(refunded_on) as refunded_on,
    sum(total_cents) as refunded_cents,
    count(*) as refund_count
  from {{ ref('stg_refunds') }}
  group by order_id
)
select
  coalesce(r.order_id, f.order_id) as order_id,
  r.return_id, r.return_status, r.return_reason, r.return_requested_on, coalesce(r.return_count, 0) as return_count,
  f.refund_type, f.refunded_on, coalesce(f.refunded_cents, 0) as refunded_cents, coalesce(f.refund_count, 0) as refund_count
from returns r
full outer join refunds f using (order_id)
