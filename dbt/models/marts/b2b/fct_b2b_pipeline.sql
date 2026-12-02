-- One row per B2B opportunity (EUR). weighted_value is NULL where the source has no win probability.
select
  opportunity_id, account_id, account_name, sector, region, account_status, owner, source, stage,
  is_won, is_lost, is_open, created_on, qualified_on, closed_on, days_to_close,
  {{ cents_to_eur('expected_value_cents') }} as expected_value_eur,
  win_probability,
  {{ cents_to_eur('weighted_value_cents') }} as weighted_value_eur,
  loss_reason, quote_versions, latest_quote_version, latest_quote_id, latest_quote_status,
  {{ cents_to_eur('latest_quote_total_cents') }} as latest_quote_total_eur,
  accepted_quote_id, accepted_on, order_id,
  {{ cents_to_eur('order_net_revenue_cents') }} as order_net_revenue_eur,
  {{ cents_to_eur('order_contribution_cents') }} as order_contribution_eur
from {{ ref('int_b2b_pipeline') }}
