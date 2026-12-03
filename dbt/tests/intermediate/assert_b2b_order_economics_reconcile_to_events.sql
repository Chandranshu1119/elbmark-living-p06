with ev as (
  select
    sum(if(event_type = 'Delivery', amount_cents, 0)) as delivered,
    sum(if(event_type = 'Payment_fee', amount_cents, 0)) as fee,
    sum(if(event_type = 'Fulfillment_cost', amount_cents, 0)) as ful,
    sum(if(event_type = 'Return_processing', amount_cents, 0)) as rp
  from {{ ref('stg_b2b_commercial_events') }}
),
ec as (
  select sum(delivered_net_cents) as delivered, -sum(payment_fee_cents) as fee,
         -sum(fulfillment_cents) as ful, -sum(return_processing_cents) as rp
  from {{ ref('int_b2b_order_economics') }}
)
select * from ev, ec
where ev.delivered != ec.delivered or ev.fee != ec.fee or ev.ful != ec.ful or ev.rp != ec.rp
