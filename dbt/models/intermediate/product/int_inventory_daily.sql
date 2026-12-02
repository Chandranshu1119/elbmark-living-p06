/*
  One row per product, warehouse and day: stock flows, stock value at standard landed cost, stock-out and
  reorder flags (var reorder_point_units, scenario_rules INVENTORY), and days of cover from the trailing
  var days_of_cover_window_days average of shipped units.
*/
with inv as (
  select
    i.*,
    avg(i.shipped_units) over (
      partition by i.product_id, i.warehouse_id order by i.day rows between {{ var('days_of_cover_window_days') - 1 }} preceding and current row
    ) as avg_daily_shipped_units
  from {{ ref('stg_inventory_daily') }} i
)
select
  inv.inventory_day_id, inv.product_id, inv.warehouse_id, p.category_id, p.supplier_id, inv.day,
  inv.opening_units, inv.receipt_units, inv.shipped_units, inv.restocked_units, inv.closing_units,
  pc.unit_landed_cost_cents,
  inv.closing_units * pc.unit_landed_cost_cents as closing_stock_value_cents,
  inv.closing_units = 0 as is_stockout,
  inv.closing_units < {{ var('reorder_point_units') }} as is_below_reorder_point,
  inv.avg_daily_shipped_units,
  safe_divide(inv.closing_units, inv.avg_daily_shipped_units) as days_of_cover
from inv
join {{ ref('stg_products') }} p using (product_id)
left join {{ ref('int_product_daily_price_cost') }} pc
  on pc.product_id = inv.product_id and pc.day = inv.day
