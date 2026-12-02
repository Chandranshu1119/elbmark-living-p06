select inventory_day_id from {{ ref('int_inventory_daily') }} where closing_stock_value_cents < 0
