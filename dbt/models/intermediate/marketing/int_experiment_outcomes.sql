/*
  One row per experiment assignment with the primary outcome and a matured, return-adjusted outcome.
  Primary outcome (experiments.primary_outcome): net merchandise booked by the customer on demand orders
  placed in the experiment window [assigned_on, horizon_end]. Return-adjusted outcome uses ledger net
  merchandise revenue for the same orders and is NULL until horizon_end + var return_maturity_days <= data cutoff
  (scenario_rules LABELS: immature outcomes stay NULL, never zero).
*/
with a as (
  select x.*, e.experiment_name, e.horizon_end, e.primary_outcome
  from {{ ref('stg_experiment_assignments') }} x
  join {{ ref('stg_experiments') }} e using (experiment_id)
),
cutoff as (select max(cutoff_on) as cutoff_on from {{ ref('stg_company') }}),
window_orders as (
  select a.assignment_id,
         count(o.order_id) as window_orders,
         coalesce(sum(o.merchandise_net_cents), 0) as window_merchandise_net_cents,
         coalesce(sum(o.net_merch_revenue_cents), 0) as window_net_merch_revenue_cents
  from a
  left join {{ ref('int_order_economics') }} o
    on o.customer_id = a.customer_id and o.is_demand_order
   and o.placed_date between a.assigned_on and a.horizon_end
  group by 1
),
emails as (
  select assignment_id, count(*) as experiment_emails_sent, countif(was_opened) as experiment_emails_opened
  from {{ ref('int_email_messages') }}
  where assignment_id is not null
  group by 1
)
select
  a.assignment_id, a.experiment_id, a.experiment_name, a.customer_id, a.variant,
  a.variant != 'Holdout' as is_treatment,
  a.allocation_probability, a.assigned_on, a.horizon_end,
  w.window_orders, w.window_orders > 0 as converted_in_window,
  w.window_merchandise_net_cents as primary_outcome_cents,
  date_add(a.horizon_end, interval {{ var('return_maturity_days') }} day) <= c.cutoff_on as is_return_matured,
  if(date_add(a.horizon_end, interval {{ var('return_maturity_days') }} day) <= c.cutoff_on, w.window_net_merch_revenue_cents, null)
    as return_adjusted_outcome_cents,
  coalesce(em.experiment_emails_sent, 0) as experiment_emails_sent,
  coalesce(em.experiment_emails_opened, 0) as experiment_emails_opened
from a
cross join cutoff c
join window_orders w using (assignment_id)
left join emails em using (assignment_id)
