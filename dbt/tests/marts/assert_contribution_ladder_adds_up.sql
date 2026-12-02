select order_id
from {{ ref('int_order_economics') }}
where gross_profit_cents + order_variable_cost_cents != contribution_before_marketing_cents
   or contribution_before_marketing_cents + marketing_cost_cents != contribution_after_marketing_cents
   or net_revenue_cents + net_product_cost_cents != gross_profit_cents
