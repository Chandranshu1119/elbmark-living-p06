-- Every successful attempt is a captured payment, and every order has a first attempt.
with a as (select countif(is_successful) ok, countif(is_first_attempt) firsts from {{ ref('fct_payment_attempts') }}),
p as (select count(*) n from {{ ref('stg_payments') }}),
o as (select count(*) n from {{ ref('fct_orders') }})
select * from a, p, o where a.ok != p.n or a.firsts != o.n
