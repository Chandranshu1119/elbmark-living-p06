{{ config(partition_by={'field': 'created_date', 'data_type': 'date', 'granularity': 'month'}) }}
-- One row per cart: contents, list-price value (EUR) and outcome. Abandoned = no order references the cart.
select
  cart_id, session_id, customer_id, is_known_customer, created_at, created_at_local, created_date,
  cart_lines, units, distinct_products, first_added_at, last_added_at,
  {{ cents_to_eur('cart_value_cents') }} as cart_value_eur,
  order_id, is_converted, is_abandoned, is_demand_converted
from {{ ref('int_carts') }}
