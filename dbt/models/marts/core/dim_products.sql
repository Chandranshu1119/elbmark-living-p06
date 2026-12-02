-- One row per product: catalogue attributes, category, supplier, warehouse and price/cost valid at the data cutoff (EUR).
with cutoff as (select max(cutoff_on) as cutoff_on from {{ ref('stg_company') }}),
current_pc as (
  select pc.product_id, pc.unit_price_cents, pc.unit_landed_cost_cents
  from {{ ref('int_product_daily_price_cost') }} pc
  join cutoff c on pc.day = c.cutoff_on
)
select
  p.product_id, p.sku, p.product_name, p.brand, p.launched_on,
  p.category_id, cat.category_name, cat.assumed_return_rate as category_assumed_return_rate,
  p.supplier_id, s.supplier_name, s.lead_time_days as supplier_lead_time_days,
  p.warehouse_id, w.warehouse_name,
  {{ cents_to_eur('p.base_price_cents') }} as base_price_eur,
  {{ cents_to_eur('p.base_landed_cost_cents') }} as base_landed_cost_eur,
  {{ cents_to_eur('pc.unit_price_cents') }} as current_price_eur,
  {{ cents_to_eur('pc.unit_landed_cost_cents') }} as current_landed_cost_eur,
  safe_divide(pc.unit_price_cents - pc.unit_landed_cost_cents, pc.unit_price_cents) as current_unit_margin_rate
from {{ ref('stg_products') }} p
join {{ ref('stg_categories') }} cat using (category_id)
join {{ ref('stg_suppliers') }} s using (supplier_id)
join {{ ref('stg_warehouses') }} w using (warehouse_id)
left join current_pc pc using (product_id)
