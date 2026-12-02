-- Campaign spend (fct_marketing_daily) equals marketing allocated to orders (fct_orders).
with s as (select sum(spend_eur) v from {{ ref('fct_marketing_daily') }}),
o as (select sum(marketing_cost_eur) v from {{ ref('fct_orders') }})
select s.v, o.v from s, o where s.v != o.v
