-- One row per stock receipt (EUR). Initial_stock receipts open the catalogue; replenishments carry supplier lead time.
select
  r.receipt_id, r.product_id, p.category_id, p.supplier_id, r.warehouse_id, r.receipt_type,
  r.receipt_type = 'Scheduled_replenishment' as is_replenishment,
  r.ordered_on, r.received_on, r.lead_time_days, s.lead_time_days as supplier_standard_lead_time_days,
  r.lead_time_days - s.lead_time_days as lead_time_deviation_days,
  r.quantity,
  {{ cents_to_eur('r.unit_cost_cents') }} as unit_cost_eur,
  {{ cents_to_eur('r.quantity * r.unit_cost_cents') }} as receipt_value_eur
from {{ ref('stg_inventory_receipts') }} r
join {{ ref('stg_products') }} p using (product_id)
join {{ ref('stg_suppliers') }} s on s.supplier_id = p.supplier_id
