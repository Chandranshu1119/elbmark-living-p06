-- One row per email consent event with its change versus the previous state.
select
  consent_event_id, customer_id, occurred_on, email_opt_in, previous_opt_in, reason, event_number, change_type
from {{ ref('int_consent_events') }}
