-- The P&L ladder must hold on every order and every item (costs are positive amounts in marts).
{% for m in ['fct_orders', 'fct_order_items'] %}
select '{{ m }}' as model, count(*) as broken_rows
from {{ ref(m) }}
where net_revenue_eur != gross_merchandise_revenue_eur - merchandise_returns_eur + shipping_revenue_eur - shipping_returns_eur
   or net_product_cost_eur != product_cost_eur - cost_recovery_eur - supplier_funding_eur
   or gross_profit_eur != net_revenue_eur - net_product_cost_eur
   or variable_cost_eur != fulfillment_cost_eur + payment_fee_eur + return_processing_cost_eur
   or contribution_before_marketing_eur != gross_profit_eur - variable_cost_eur
   or contribution_after_marketing_eur != contribution_before_marketing_eur - marketing_cost_eur
having count(*) > 0
{% if not loop.last %}union all{% endif %}
{% endfor %}
