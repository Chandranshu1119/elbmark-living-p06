{{ config(partition_by={'field': 'shipped_on', 'data_type': 'date', 'granularity': 'month'}, cluster_by=['carrier', 'warehouse_id']) }}
-- One row per shipment (parcel): delivery performance and fulfillment cost (EUR, positive).
select
  shipment_id, order_id, customer_id, warehouse_id, carrier, parcel_number, parcels_in_order,
  placed_date, shipped_on, promised_delivery_on, delivered_on,
  shipment_lines, units, days_order_to_ship, transit_days, days_order_to_delivery,
  is_delivered, is_on_time, is_late, days_late,
  {{ cents_to_eur('carrier_cents') }} as carrier_cost_eur,
  {{ cents_to_eur('pick_pack_cents') }} as pick_pack_cost_eur,
  {{ cents_to_eur('packaging_cents') }} as packaging_cost_eur,
  {{ cents_to_eur('fulfillment_cost_cents') }} as fulfillment_cost_eur
from {{ ref('int_shipments') }}
