/*
  One row per shipment (parcel): items, fulfillment cost and delivery performance.
  On time = delivered on or before the promised date. Undelivered parcels are neither on time nor late.
*/
with items as (
  select shipment_id, count(*) as shipment_lines, sum(quantity) as units
  from {{ ref('stg_shipment_items') }}
  group by 1
)
select
  s.shipment_id, s.order_id, o.customer_id, s.warehouse_id, s.carrier,
  o.placed_date, s.shipped_on, s.promised_delivery_on, s.delivered_on,
  row_number() over (partition by s.order_id order by s.shipped_on, s.shipment_id) as parcel_number,
  count(*) over (partition by s.order_id) as parcels_in_order,
  coalesce(i.shipment_lines, 0) as shipment_lines,
  coalesce(i.units, 0) as units,
  date_diff(s.shipped_on, o.placed_date, day) as days_order_to_ship,
  date_diff(s.delivered_on, s.shipped_on, day) as transit_days,
  date_diff(s.delivered_on, o.placed_date, day) as days_order_to_delivery,
  s.delivered_on is not null as is_delivered,
  s.delivered_on is not null and s.delivered_on <= s.promised_delivery_on as is_on_time,
  s.delivered_on > s.promised_delivery_on as is_late,
  greatest(date_diff(s.delivered_on, s.promised_delivery_on, day), 0) as days_late,
  f.carrier_cents, f.pick_pack_cents, f.packaging_cents, f.total_cents as fulfillment_cost_cents
from {{ ref('stg_shipments') }} s
join {{ ref('stg_orders') }} o using (order_id)
left join items i using (shipment_id)
left join {{ ref('stg_fulfillment_costs') }} f using (shipment_id)
