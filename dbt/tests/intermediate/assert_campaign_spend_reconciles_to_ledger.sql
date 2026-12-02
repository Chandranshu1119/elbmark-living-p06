with l as (select -sum(amount_cents) v from {{ ref('stg_commerce_ledger') }} where component = 'MARKETING'),
c as (select sum(spend_cents) v from {{ ref('int_campaign_daily') }})
select l.v, c.v from l, c where l.v != c.v
