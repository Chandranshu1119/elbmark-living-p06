{#
  Standard P&L columns for marts, from an intermediate model that carries ledger-signed cents
  (revenue > 0, costs < 0). In marts every cost and deduction is a POSITIVE EUR amount and the
  net / profit / contribution columns already subtract them:

    net_revenue                    = gross_merchandise_revenue - merchandise_returns + shipping_revenue - shipping_returns
    net_product_cost               = product_cost - cost_recovery - supplier_funding
    gross_profit                   = net_revenue - net_product_cost
    variable_cost                  = fulfillment_cost + payment_fee + return_processing_cost
    contribution_before_marketing  = gross_profit - variable_cost
    contribution_after_marketing   = contribution_before_marketing - marketing_cost
#}
{% macro pnl_eur_columns() -%}
  {{ cents_to_eur('merch_revenue_cents') }} as gross_merchandise_revenue_eur,
  {{ cents_to_eur('-return_credit_merch_cents') }} as merchandise_returns_eur,
  {{ cents_to_eur('shipping_revenue_cents') }} as shipping_revenue_eur,
  {{ cents_to_eur('-return_credit_shipping_cents') }} as shipping_returns_eur,
  {{ cents_to_eur('net_revenue_cents') }} as net_revenue_eur,
  {{ cents_to_eur('-product_cogs_cents') }} as product_cost_eur,
  {{ cents_to_eur('cogs_recovery_cents') }} as cost_recovery_eur,
  {{ cents_to_eur('supplier_funding_cents') }} as supplier_funding_eur,
  {{ cents_to_eur('-net_product_cost_cents') }} as net_product_cost_eur,
  {{ cents_to_eur('gross_profit_cents') }} as gross_profit_eur,
  {{ cents_to_eur('-fulfillment_cents') }} as fulfillment_cost_eur,
  {{ cents_to_eur('-payment_fees_cents') }} as payment_fee_eur,
  {{ cents_to_eur('-return_processing_cents') }} as return_processing_cost_eur,
  {{ cents_to_eur('-order_variable_cost_cents') }} as variable_cost_eur,
  {{ cents_to_eur('contribution_before_marketing_cents') }} as contribution_before_marketing_eur,
  {{ cents_to_eur('-marketing_cost_cents') }} as marketing_cost_eur,
  {{ cents_to_eur('contribution_after_marketing_cents') }} as contribution_after_marketing_eur
{%- endmacro %}
