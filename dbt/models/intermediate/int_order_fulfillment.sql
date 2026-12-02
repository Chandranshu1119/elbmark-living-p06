-- Shipments rolled up to order grain (an order can ship in several parcels).
select
  order_id,
  count(*) as shipment_count,
  min(shipped_on) as first_shipped_on,
  max(shipped_on) as last_shipped_on,
  if(countif(delivered_on is null) = 0, max(delivered_on), null) as fully_delivered_on,
  countif(delivered_on is not null) as delivered_shipments,
  countif(delivered_on > promised_delivery_on) as late_shipments
from {{ ref('stg_shipments') }}
group by order_id
