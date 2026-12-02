-- Campaign spend allocated to orders (one allocation per paid order). The source stores cost as a positive number;
-- it is negated here so it follows the ledger sign convention (costs < 0). Totals reconcile to ledger MARKETING.
select
  order_id,
  -sum(cost_cents) as marketing_cost_cents,
  any_value(campaign_id) as allocated_campaign_id,
  any_value(allocation_class) as acquisition_class,  -- First_paid_checkout | Repeat_paid_checkout
  count(*) as allocation_rows
from {{ ref('stg_marketing_cost_allocations') }}
group by order_id
