-- One row per promotion: offer, window, discount and the share funded by suppliers (EUR on items lives in fct_order_items).
select
  promotion_id, promotion_name, starts_on, ends_on,
  date_diff(ends_on, starts_on, day) + 1 as promotion_days,
  discount_bps, discount_bps / 10000 as discount_rate,
  supplier_funding_bps, supplier_funding_bps / 10000 as supplier_funding_rate,
  eligibility_rule,
  if(promotion_id like 'CRM-%', 'CRM offer', 'Sitewide sale') as promotion_type
from {{ ref('stg_promotions') }}
