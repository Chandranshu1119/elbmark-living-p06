-- Parcel-level fulfillment cost equals order-level fulfillment cost (both come from the ledger's FULFILLMENT).
with s as (select sum(fulfillment_cost_eur) v from {{ ref('fct_shipments') }}),
o as (select sum(fulfillment_cost_eur) v from {{ ref('fct_orders') }})
select s.v, o.v from s, o where s.v != o.v
