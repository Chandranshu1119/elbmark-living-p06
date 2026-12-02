-- Each model attributes every paid order exactly once (weights sum to the paid order count).
with p as (select count(*) n from {{ ref('stg_payments') }}),
c as (select sum(first_touch_orders) ft, sum(last_touch_orders) lt, sum(linear_orders) li from {{ ref('int_campaign_daily') }})
select * from p, c
where abs(c.ft - p.n) > 0.01 or abs(c.lt - p.n) > 0.01 or abs(c.li - p.n) > 0.01
