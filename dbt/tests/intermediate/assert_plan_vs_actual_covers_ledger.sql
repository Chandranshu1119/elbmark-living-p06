-- Category-month actuals must account for every non-marketing item ledger cent (no month outside the calendar).
with a as (select sum(actual_contribution_before_marketing_cents) v from {{ ref('int_plan_vs_actual') }}),
e as (select sum(amount_cents) v from {{ ref('int_item_ledger_entries') }} where component != 'MARKETING')
select a.v, e.v from a, e where a.v != e.v
