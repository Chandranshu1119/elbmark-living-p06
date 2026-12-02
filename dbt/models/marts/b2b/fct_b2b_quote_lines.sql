-- One row per B2B quote line (EUR): pricing, expected margin and stock eligibility at quote and acceptance.
select
  ql.quote_line_id, ql.quote_id, q.opportunity_id, o.account_id, ql.product_id, ql.warehouse_id,
  q.version as quote_version, q.status as quote_status, q.issued_on,
  ql.quantity, ql.discount_bps,
  {{ cents_to_eur('ql.unit_price_cents') }} as unit_price_eur,
  {{ cents_to_eur('ql.discount_cents') }} as discount_eur,
  {{ cents_to_eur('ql.net_amount_cents') }} as net_amount_eur,
  {{ cents_to_eur('ql.unit_landed_cost_cents * ql.quantity') }} as landed_cost_eur,
  {{ cents_to_eur('ql.net_amount_cents - ql.unit_landed_cost_cents * ql.quantity') }} as expected_gross_margin_eur,
  ql.available_units_at_quote, ql.stock_eligible,
  ql.available_units_at_acceptance, ql.acceptance_stock_eligible
from {{ ref('stg_b2b_quote_lines') }} ql
join {{ ref('stg_b2b_quotes') }} q using (quote_id)
join {{ ref('stg_b2b_opportunities') }} o on o.opportunity_id = q.opportunity_id
