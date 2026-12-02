select s.shipment_id
from {{ ref('stg_shipments') }} s
join {{ ref('stg_orders') }} o using (order_id)
where s.shipped_on < o.placed_date
