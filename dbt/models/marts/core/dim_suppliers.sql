-- One row per supplier with its catalogue size.
select s.supplier_id, s.supplier_name, s.lead_time_days, count(p.product_id) as products
from {{ ref('stg_suppliers') }} s
left join {{ ref('stg_products') }} p using (supplier_id)
group by 1, 2, 3
