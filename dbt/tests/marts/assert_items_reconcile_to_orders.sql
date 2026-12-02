with o as (select sum(net_revenue_eur) r, sum(contribution_after_marketing_eur) c, sum(booked_net_merchandise_eur) b from {{ ref('fct_orders') }}),
i as (select sum(net_revenue_eur) r, sum(contribution_after_marketing_eur) c, sum(booked_net_merchandise_eur) b from {{ ref('fct_order_items') }})
select * from o, i where o.r != i.r or o.c != i.c or o.b != i.b
