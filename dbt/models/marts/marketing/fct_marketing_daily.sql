{{ config(
    partition_by={'field': 'activity_date', 'data_type': 'date', 'granularity': 'month'},
    cluster_by=['channel_id', 'campaign_id']
) }}
/*
  One row per campaign and day. EUR. Additive measures only; ratios (ROAS, CPC, CTR, CAC) are defined as
  semantic-layer metrics. Attribution: pick ONE model per analysis, never add first/last/linear together.
    *_booked_merchandise_eur  booked net merchandise at paid checkout (source attribution basis)
    *_net_revenue_eur         realised ledger net revenue (after returns, recognized on delivery)
    *_contribution_eur        realised contribution before marketing
*/
select
  campaign_day_key, campaign_id, campaign_name, channel_id, channel_class, objective, activity_date,
  {{ cents_to_eur('spend_cents') }} as spend_eur,
  impressions, clicks, sessions,
  {%- for m in ['first_touch', 'last_touch', 'linear'] %}
  {{ m }}_orders,
  {{ cents_to_eur(m ~ '_merchandise_cents') }} as {{ m }}_booked_merchandise_eur,
  round({{ cents_to_eur(m ~ '_net_revenue_cents') }}, 2) as {{ m }}_net_revenue_eur,
  round({{ cents_to_eur(m ~ '_contribution_cents') }}, 2) as {{ m }}_contribution_eur{{ ',' if not loop.last }}
  {%- endfor %}
from {{ ref('int_campaign_daily') }}
