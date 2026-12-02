/*
  One row per product and day (launch to data cutoff) with the list price and standard landed cost valid that day.
  price_history / cost_history periods are half-open [valid_from, valid_to); open periods have valid_to NULL.
*/
with cutoff as (select max(cutoff_on) as cutoff_on from {{ ref('stg_company') }}),
days as (
  select p.product_id, p.category_id, p.supplier_id, d as day
  from {{ ref('stg_products') }} p
  cross join cutoff c
  cross join unnest(generate_date_array(p.launched_on, c.cutoff_on)) as d
)
select
  concat(d.product_id, '|', cast(d.day as string)) as product_day_key,
  d.product_id, d.category_id, d.supplier_id, d.day,
  pr.price_id, pr.unit_price_cents, pr.reason as price_reason,
  co.cost_id, co.unit_landed_cost_cents,
  pr.unit_price_cents - co.unit_landed_cost_cents as unit_margin_cents,
  safe_divide(pr.unit_price_cents - co.unit_landed_cost_cents, pr.unit_price_cents) as unit_margin_rate
from days d
left join {{ ref('stg_price_history') }} pr
  on pr.product_id = d.product_id and d.day >= pr.valid_from and d.day < coalesce(pr.valid_to, date '9999-12-31')
left join {{ ref('stg_cost_history') }} co
  on co.product_id = d.product_id and d.day >= co.valid_from and d.day < coalesce(co.valid_to, date '9999-12-31')
