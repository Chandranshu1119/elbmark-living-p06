select inventory_day_id from {{ ref('stg_inventory_daily') }}
where opening_units + receipt_units - shipped_units + restocked_units != closing_units
