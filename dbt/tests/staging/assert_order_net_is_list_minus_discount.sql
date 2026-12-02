select order_id from {{ ref('stg_orders') }}
where merchandise_net_cents != merchandise_list_cents - discount_cents
