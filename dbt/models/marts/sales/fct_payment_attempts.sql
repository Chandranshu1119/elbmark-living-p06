{{ config(partition_by={'field': 'attempted_on', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per payment attempt (EUR). Failure reasons are only set on failed attempts.
select
  attempt_id, order_id, customer_id, attempted_on, attempt_number, is_first_attempt, is_last_attempt,
  outcome, failure_reason, is_successful, is_failed, is_recovered_failure, order_paid, payment_method, order_status,
  {{ cents_to_eur('amount_cents') }} as amount_eur
from {{ ref('int_payment_attempts') }}
