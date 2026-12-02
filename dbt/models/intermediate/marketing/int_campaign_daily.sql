/*
  One row per campaign and day: spend, impressions, clicks, sessions and attributed orders/booked merchandise
  for each attribution model. Attribution is descriptive (scenario_rules ATTRIBUTION: 30-day known-session
  lookback, not causal lift) and is dated on the order date. Never add the three models together.
  Spend is positive cents here (source sign); it reconciles to ledger MARKETING.
*/
with spend as (
  select campaign_id, spend_on as activity_date,
         sum(spend_cents) as spend_cents, sum(impressions) as impressions, sum(clicks) as clicks
  from {{ ref('stg_campaign_daily_spend') }}
  group by 1, 2
),
sessions as (
  select campaign_id, started_date as activity_date, count(*) as sessions
  from {{ ref('stg_sessions') }}
  where campaign_id is not null
  group by 1, 2
),
attr as (
  select
    a.campaign_id, o.placed_date as activity_date,
    sum(if(a.model = 'First_touch', a.weight, 0)) as first_touch_orders,
    sum(if(a.model = 'First_touch', a.attributed_merchandise_cents, 0)) as first_touch_merchandise_cents,
    sum(if(a.model = 'Last_touch', a.weight, 0)) as last_touch_orders,
    sum(if(a.model = 'Last_touch', a.attributed_merchandise_cents, 0)) as last_touch_merchandise_cents,
    sum(if(a.model = 'Linear', a.weight, 0)) as linear_orders,
    sum(if(a.model = 'Linear', a.attributed_merchandise_cents, 0)) as linear_merchandise_cents
  from {{ ref('stg_marketing_attribution') }} a
  join {{ ref('stg_orders') }} o using (order_id)
  group by 1, 2
),
spine as (
  select campaign_id, activity_date from spend
  union distinct select campaign_id, activity_date from sessions
  union distinct select campaign_id, activity_date from attr
)
select
  concat(sp.campaign_id, '|', cast(sp.activity_date as string)) as campaign_day_key,
  sp.campaign_id, c.campaign_name, c.channel_id, ch.channel_class, c.objective,
  sp.activity_date,
  coalesce(s.spend_cents, 0) as spend_cents,
  coalesce(s.impressions, 0) as impressions,
  coalesce(s.clicks, 0) as clicks,
  coalesce(se.sessions, 0) as sessions,
  coalesce(a.first_touch_orders, 0) as first_touch_orders,
  coalesce(a.first_touch_merchandise_cents, 0) as first_touch_merchandise_cents,
  coalesce(a.last_touch_orders, 0) as last_touch_orders,
  coalesce(a.last_touch_merchandise_cents, 0) as last_touch_merchandise_cents,
  coalesce(a.linear_orders, 0) as linear_orders,
  coalesce(a.linear_merchandise_cents, 0) as linear_merchandise_cents
from spine sp
join {{ ref('stg_campaigns') }} c using (campaign_id)
left join {{ ref('stg_channels') }} ch on ch.channel_id = c.channel_id
left join spend s using (campaign_id, activity_date)
left join sessions se using (campaign_id, activity_date)
left join attr a using (campaign_id, activity_date)
