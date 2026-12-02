-- One row per experiment assignment (EUR). Compare variants with averages per assigned customer, not totals.
select
  assignment_id, experiment_id, experiment_name, customer_id, variant, is_treatment, allocation_probability,
  assigned_on, horizon_end, window_orders, converted_in_window,
  {{ cents_to_eur('primary_outcome_cents') }} as primary_outcome_eur,
  is_return_matured,
  {{ cents_to_eur('return_adjusted_outcome_cents') }} as return_adjusted_outcome_eur,
  experiment_emails_sent, experiment_emails_opened
from {{ ref('int_experiment_outcomes') }}
