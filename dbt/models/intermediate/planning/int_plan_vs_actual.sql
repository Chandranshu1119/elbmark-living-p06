/*
  One row per category and month: B2C actuals from the item ledger next to the budget of the planning version
  whose horizon covers that month (versions do not overlap, so there is exactly one).
  Actuals: net merchandise revenue = merch revenue + merch return credits; contribution before marketing =
  all non-marketing ledger components. Both by ledger date (recognition basis). B2B is excluded.
*/
with actual as (
  select
    p.category_id,
    date_trunc(e.occurred_on, month) as month,
    sum(if(e.component in ('MERCH_REVENUE', 'RETURN_CREDIT_MERCH'), e.amount_cents, 0)) as actual_net_merchandise_revenue_cents,
    sum(if(e.component != 'MARKETING', e.amount_cents, 0)) as actual_contribution_before_marketing_cents
  from {{ ref('int_item_ledger_entries') }} e
  join {{ ref('stg_order_items') }} i using (order_item_id)
  join {{ ref('stg_products') }} p using (product_id)
  group by 1, 2
),
plan as (
  select b.category_id, b.month, b.planning_version_id, b.basis,
         b.net_merchandise_revenue_cents as plan_net_merchandise_revenue_cents,
         b.contribution_before_marketing_cents as plan_contribution_before_marketing_cents
  from {{ ref('stg_category_budget') }} b
  join {{ ref('stg_planning_versions') }} v using (planning_version_id)
  where b.month between v.horizon_start and v.horizon_end
),
spine as (
  select c.category_id, c.category_name, m.month, m.period_role
  from {{ ref('stg_categories') }} c
  cross join {{ ref('stg_calendar_months') }} m
)
select
  concat(s.category_id, '|', cast(s.month as string)) as category_month_key,
  s.category_id, s.category_name, s.month, s.period_role,
  pl.planning_version_id, pl.basis as plan_basis,
  a.actual_net_merchandise_revenue_cents,
  pl.plan_net_merchandise_revenue_cents,
  a.actual_net_merchandise_revenue_cents - pl.plan_net_merchandise_revenue_cents as net_merchandise_revenue_variance_cents,
  a.actual_contribution_before_marketing_cents,
  pl.plan_contribution_before_marketing_cents,
  a.actual_contribution_before_marketing_cents - pl.plan_contribution_before_marketing_cents as contribution_variance_cents
from spine s
left join actual a using (category_id, month)
left join plan pl using (category_id, month)
