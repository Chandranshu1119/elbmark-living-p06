select o.order_id
from {{ ref('int_order_economics') }} o
left join (
  select order_id, sum(net_revenue_cents) nr, sum(contribution_before_marketing_cents) cbm, sum(contribution_after_marketing_cents) cam
  from {{ ref('int_order_item_economics') }} group by 1
) i using (order_id)
where coalesce(i.nr, 0) != o.net_revenue_cents
   or coalesce(i.cbm, 0) != o.contribution_before_marketing_cents
   or coalesce(i.cam, 0) != o.contribution_after_marketing_cents
