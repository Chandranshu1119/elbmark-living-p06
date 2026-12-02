/*
  One row per payment attempt with its place in the order's payment journey. A failed attempt is "recovered"
  when the same order is paid by a later attempt. Method is known only for successful captures.
*/
with a as (
  select
    pa.*,
    max(pa.attempt_number) over (partition by pa.order_id) as attempts_for_order,
    logical_or(pa.outcome = 'Successful') over (partition by pa.order_id) as order_paid
  from {{ ref('stg_payment_attempts') }} pa
)
select
  a.attempt_id, a.order_id, o.customer_id, a.attempted_on, a.attempt_number,
  a.attempt_number = 1 as is_first_attempt,
  a.attempt_number = a.attempts_for_order as is_last_attempt,
  a.amount_cents, a.outcome, a.failure_reason,
  a.outcome = 'Successful' as is_successful,
  a.outcome = 'Failed' as is_failed,
  a.outcome = 'Failed' and a.order_paid as is_recovered_failure,
  a.order_paid,
  p.method as payment_method,
  o.status as order_status
from a
join {{ ref('stg_orders') }} o using (order_id)
left join {{ ref('stg_payments') }} p using (attempt_id)
