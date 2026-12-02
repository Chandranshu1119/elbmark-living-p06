select order_item_id from {{ ref('stg_order_items') }}
where net_amount_cents != quantity * unit_price_cents - discount_cents
