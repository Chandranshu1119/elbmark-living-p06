with s as (select countif(placed_order) n from {{ ref('int_session_funnel') }}),
o as (select count(*) n from {{ ref('stg_orders') }})
select s.n, o.n from s, o where s.n != o.n
