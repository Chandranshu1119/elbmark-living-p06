-- One row per consent event, classified against the customer's previous state (initial, opt-in, opt-out, unchanged).
with e as (
  select
    *,
    lag(email_opt_in) over (partition by customer_id order by occurred_on, consent_event_id) as previous_opt_in,
    row_number() over (partition by customer_id order by occurred_on, consent_event_id) as event_number
  from {{ ref('stg_customer_consent_events') }}
)
select
  consent_event_id, customer_id, occurred_on, email_opt_in, previous_opt_in, reason, event_number,
  case
    when previous_opt_in is null then 'Initial'
    when email_opt_in and not previous_opt_in then 'Opt_in'
    when not email_opt_in and previous_opt_in then 'Opt_out'
    else 'Unchanged'
  end as change_type
from e
