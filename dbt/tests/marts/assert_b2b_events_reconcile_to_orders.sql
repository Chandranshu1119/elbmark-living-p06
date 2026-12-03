-- Delivered value, payment fees, fulfillment and return processing in the B2B event mart equal fct_b2b_orders.
with ev as (
  select
    sum(if(event_type = 'Delivery', amount_eur, 0)) as delivered,
    sum(if(event_type = 'Payment_fee', amount_eur, 0)) as fee,
    sum(if(event_type = 'Fulfillment_cost', amount_eur, 0)) as ful,
    sum(if(event_type = 'Return_processing', amount_eur, 0)) as rp
  from {{ ref('fct_b2b_commercial_events') }}
),
o as (
  select sum(delivered_net_merchandise_eur) as delivered, sum(payment_fee_eur) as fee,
         sum(fulfillment_cost_eur) as ful, sum(return_processing_cost_eur) as rp
  from {{ ref('fct_b2b_orders') }}
)
select * from ev, o
where ev.delivered != o.delivered or ev.fee != o.fee or ev.ful != o.ful or ev.rp != o.rp
