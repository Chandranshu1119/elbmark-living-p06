/*
  One row per B2B opportunity: stage, timing, weighted pipeline value, quote history (versions, latest,
  accepted) and the resulting order.
*/
with quotes as (
  select
    opportunity_id,
    count(*) as quote_versions,
    max(version) as latest_quote_version,
    array_agg(struct(quote_id, status, total_cents, issued_on) order by version desc limit 1)[offset(0)] as latest_quote,
    any_value(if(status = 'Accepted', quote_id, null)) as accepted_quote_id,
    max(if(status = 'Accepted', accepted_on, null)) as accepted_on
  from {{ ref('stg_b2b_quotes') }}
  group by opportunity_id
),
orders as (
  select opportunity_id, any_value(order_id) as order_id, sum(net_revenue_cents) as order_net_revenue_cents,
         sum(contribution_cents) as order_contribution_cents
  from {{ ref('int_b2b_order_economics') }}
  group by opportunity_id
)
select
  op.opportunity_id, op.account_id, a.account_name, a.sector, a.region, a.status as account_status,
  op.owner, op.source, op.stage,
  op.stage = 'Won' as is_won, op.stage = 'Lost' as is_lost, op.stage not in ('Won', 'Lost') as is_open,
  op.created_on, op.qualified_on, op.closed_on,
  date_diff(op.closed_on, op.created_on, day) as days_to_close,
  op.expected_value_cents, op.win_probability,
  cast(round(op.expected_value_cents * op.win_probability) as int64) as weighted_value_cents,
  op.loss_reason,
  coalesce(q.quote_versions, 0) as quote_versions,
  q.latest_quote_version, q.latest_quote.quote_id as latest_quote_id, q.latest_quote.status as latest_quote_status,
  q.latest_quote.total_cents as latest_quote_total_cents,
  q.accepted_quote_id, q.accepted_on,
  o.order_id, o.order_net_revenue_cents, o.order_contribution_cents
from {{ ref('stg_b2b_opportunities') }} op
join {{ ref('stg_b2b_accounts') }} a using (account_id)
left join quotes q using (opportunity_id)
left join orders o using (opportunity_id)
