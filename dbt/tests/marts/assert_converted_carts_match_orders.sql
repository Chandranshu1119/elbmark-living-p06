with c as (select countif(is_converted) n from {{ ref('fct_carts') }}),
o as (select count(*) n from {{ ref('fct_orders') }})
select c.n, o.n from c, o where c.n != o.n
