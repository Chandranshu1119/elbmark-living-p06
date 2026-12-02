select order_id from {{ ref('stg_orders') }}
where total_cents != merchandise_net_cents + shipping_charge_cents
