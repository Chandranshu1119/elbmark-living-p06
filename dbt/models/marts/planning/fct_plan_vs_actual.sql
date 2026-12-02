-- One row per category and month: B2C actuals (ledger, recognition basis) vs budget (EUR).
-- Future months (period_role = future_budget) have a plan but no actuals.
select
  category_month_key, category_id, category_name, month, period_role, planning_version_id, plan_basis,
  {{ cents_to_eur('actual_net_merchandise_revenue_cents') }} as actual_net_merchandise_revenue_eur,
  {{ cents_to_eur('plan_net_merchandise_revenue_cents') }} as plan_net_merchandise_revenue_eur,
  {{ cents_to_eur('net_merchandise_revenue_variance_cents') }} as net_merchandise_revenue_variance_eur,
  {{ cents_to_eur('actual_contribution_before_marketing_cents') }} as actual_contribution_before_marketing_eur,
  {{ cents_to_eur('plan_contribution_before_marketing_cents') }} as plan_contribution_before_marketing_eur,
  {{ cents_to_eur('contribution_variance_cents') }} as contribution_variance_eur
from {{ ref('int_plan_vs_actual') }}
