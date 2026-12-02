with c as (select sum(net_revenue_eur) v, sum(order_count) n from {{ ref('dim_customers') }}),
o as (select sum(net_revenue_eur) v, count(*) n from {{ ref('fct_orders') }} where is_demand_order)
select c.v, o.v, c.n, o.n from c, o where c.v != o.v or c.n != o.n
