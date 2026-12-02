-- Exactly one first order per buyer.
with f as (select count(*) n from {{ ref('fct_orders') }} where is_first_order),
b as (select countif(is_buyer) n from {{ ref('dim_customers') }})
select f.n, b.n from f, b where f.n != b.n
