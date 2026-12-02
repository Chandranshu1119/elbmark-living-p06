"""Generates models/semantic/_semantic_models.yml and _metrics.yml. Run from dbt/: python scripts/gen_semantic.py"""
import yaml

def cat(*names): return [{"name": n, "type": "categorical"} for n in names]
def tday(name, desc=None, gran="day"):
    d = {"name": name, "type": "time", "type_params": {"time_granularity": gran}}
    if desc: d["description"] = desc
    return d
def m(name, agg, expr, desc, **kw):
    d = {"name": name, "agg": agg, "expr": expr, "description": desc}; d.update(kw); return d
def when(cond, col): return f"case when {cond} then {col} else 0 end"
DEMAND = "is_demand_order"

SM = [
 {"name": "orders", "model": "ref('fct_orders')", "description": "B2C orders (one row per order, all statuses). P&L is ledger-based; costs are positive.",
  "defaults": {"agg_time_dimension": "placed_date"},
  "entities": [{"name": "sales_order", "type": "primary", "expr": "order_id"}, {"name": "customer", "type": "foreign", "expr": "customer_id"},
               {"name": "session", "type": "foreign", "expr": "session_id"}, {"name": "campaign", "type": "foreign", "expr": "checkout_campaign_id"}],
  "dimensions": [tday("placed_date", "Order placement date (Berlin)."), tday("cohort_month", "Month of the customer's first demand order.", "month")]
     + cat("status", "payment_method", "acquisition_class", "return_status", "return_reason", "refund_type",
           "is_demand_order", "is_cancelled", "is_pending_payment", "is_first_order", "has_return", "has_recognized_revenue"),
  "measures": [
     m("orders_placed", "count", "order_id", "All orders placed, any status."),
     m("demand_orders", "sum", when(DEMAND, 1), "Orders that were paid and not cancelled."),
     m("first_orders", "sum", when("is_first_order", 1), "First demand order of each customer (= new customers)."),
     m("demand_units", "sum", when(DEMAND, "units"), "Units on demand orders."),
     m("booked_net_merchandise", "sum", when(DEMAND, "booked_net_merchandise_eur"), "Net merchandise value at checkout on demand orders (EUR)."),
     m("discount_amount", "sum", when(DEMAND, "discount_eur"), "Discounts on demand orders (EUR)."),
     m("orders_with_return", "sum", when(f"{DEMAND} and has_return", 1), "Demand orders with a return."),
     m("gross_merchandise_revenue", "sum", "gross_merchandise_revenue_eur", "Merchandise revenue recognized on delivery, before returns (EUR)."),
     m("merchandise_returns", "sum", "merchandise_returns_eur", "Merchandise credited back on returns (EUR, positive)."),
     m("shipping_revenue", "sum", "shipping_revenue_eur", "Shipping charges recognized on final delivery (EUR)."),
     m("shipping_returns", "sum", "shipping_returns_eur", "Shipping credited back on returns (EUR, positive)."),
     m("net_revenue", "sum", "net_revenue_eur", "Recognized revenue net of returns (EUR)."),
     m("product_cost", "sum", "product_cost_eur", "Standard landed cost of delivered goods (EUR)."),
     m("cost_recovery", "sum", "cost_recovery_eur", "Product cost recovered from resellable returns (EUR)."),
     m("supplier_funding", "sum", "supplier_funding_eur", "Vendor funding of promotions, net of reversals on returns (EUR)."),
     m("net_product_cost", "sum", "net_product_cost_eur", "Product cost - recovery - supplier funding (EUR)."),
     m("gross_profit", "sum", "gross_profit_eur", "Net revenue - net product cost (EUR)."),
     m("fulfillment_cost", "sum", "fulfillment_cost_eur", "Carrier, pick & pack and packaging (EUR)."),
     m("payment_fees", "sum", "payment_fee_eur", "Payment processing fees, including on cancelled orders (EUR)."),
     m("return_processing_cost", "sum", "return_processing_cost_eur", "Cost of handling returns (EUR)."),
     m("variable_cost", "sum", "variable_cost_eur", "Fulfillment + payment fees + return processing (EUR)."),
     m("contribution_before_marketing", "sum", "contribution_before_marketing_eur", "Gross profit - variable cost (EUR)."),
     m("marketing_cost", "sum", "marketing_cost_eur", "Campaign spend allocated to orders by booked value (EUR); dated on the order."),
     m("acquisition_marketing_cost", "sum", when("acquisition_class = 'First_paid_checkout'", "marketing_cost_eur"), "Marketing allocated to customers' first paid checkouts (EUR)."),
     m("contribution_after_marketing", "sum", "contribution_after_marketing_eur", "Contribution before marketing - marketing cost (EUR)."),
     m("refunded_amount", "sum", "refunded_eur", "Cash refunded for returns and cancellations (EUR)."),
  ]},
 {"name": "order_items", "model": "ref('fct_order_items')", "description": "B2C order items; same P&L ladder as orders, at product grain.",
  "defaults": {"agg_time_dimension": "item_placed_date"},
  "entities": [{"name": "order_item", "type": "primary", "expr": "order_item_id"}, {"name": "sales_order", "type": "foreign", "expr": "order_id"},
               {"name": "product", "type": "foreign", "expr": "product_id"}],
  "dimensions": [dict(tday("item_placed_date", "Order placement date (Berlin)."), expr="placed_date")]
     + [{"name": "item_is_demand_order", "type": "categorical", "expr": "is_demand_order"}, {"name": "is_promoted", "type": "categorical"}, {"name": "promotion_id", "type": "categorical"}],
  "measures": [
     m("units_sold", "sum", when(DEMAND, "quantity"), "Units on demand orders."),
     m("units_shipped", "sum", "shipped_quantity", "Units shipped."),
     m("units_returned", "sum", "returned_quantity", "Units received back from customers."),
     m("units_restocked", "sum", "restocked_quantity", "Returned units put back into sellable stock."),
     m("item_booked_net_merchandise", "sum", when(DEMAND, "booked_net_merchandise_eur"), "Booked net merchandise on demand orders (EUR)."),
     m("item_net_revenue", "sum", "net_revenue_eur", "Net revenue at item grain (EUR)."),
     m("item_gross_profit", "sum", "gross_profit_eur", "Gross profit at item grain (EUR)."),
     m("item_contribution_before_marketing", "sum", "contribution_before_marketing_eur", "Contribution before marketing at item grain (EUR)."),
     m("item_marketing_cost", "sum", "marketing_cost_eur", "Order marketing split to items by booked value (EUR)."),
     m("item_contribution_after_marketing", "sum", "contribution_after_marketing_eur", "Contribution after marketing at item grain (EUR)."),
  ]},
 {"name": "returns", "model": "ref('fct_returns')", "description": "Returned order items.",
  "defaults": {"agg_time_dimension": "requested_on"},
  "entities": [{"name": "return_item", "type": "primary", "expr": "return_item_id"}, {"name": "order_item", "type": "foreign", "expr": "order_item_id"},
               {"name": "product", "type": "foreign", "expr": "product_id"}],
  "dimensions": [tday("requested_on", "Date the return was requested.")] + cat("return_reason", "return_status", "condition", "is_resellable", "is_refunded"),
  "measures": [
     m("return_lines", "count", "return_item_id", "Returned order-item lines."),
     m("units_requested_for_return", "sum", "requested_quantity", "Units customers asked to return."),
     m("refunded_return_amount", "sum", "refunded_eur", "Refunded on returned items (EUR)."),
     m("recoverable_cost", "sum", "recoverable_cost_eur", "Product cost recoverable from returned items (EUR)."),
  ]},
 {"name": "customers", "model": "ref('dim_customers')", "description": "Customers with acquisition and lifetime stats.",
  "defaults": {"agg_time_dimension": "first_seen_on"},
  "entities": [{"name": "customer", "type": "primary", "expr": "customer_id"}],
  "dimensions": [tday("first_seen_on", "First time the customer was seen."), dict(tday("customer_cohort_month", "Month of first demand order.", "month"), expr="cohort_month")]
     + cat("country", "preferred_category_name", "initial_channel_name", "initial_channel_class", "is_email_opted_in", "is_buyer", "is_repeat_buyer", "first_order_acquisition_class"),
  "measures": [
     m("customers", "count", "customer_id", "Customers."),
     m("buyers", "sum", when("is_buyer", 1), "Customers with at least one demand order."),
     m("repeat_buyers", "sum", when("is_repeat_buyer", 1), "Customers with two or more demand orders."),
     m("lifetime_contribution_after_marketing", "sum", "lifetime_contribution_after_marketing_eur", "Lifetime contribution after marketing (EUR)."),
  ]},
 {"name": "products", "model": "ref('dim_products')", "description": "Product catalogue (dimension only).",
  "entities": [{"name": "product", "type": "primary", "expr": "product_id"}],
  "dimensions": cat("product_name", "brand", "category_id", "category_name", "supplier_name", "warehouse_name")},
 {"name": "campaigns", "model": "ref('dim_campaigns')", "description": "Campaigns and channels (dimension only).",
  "entities": [{"name": "campaign", "type": "primary", "expr": "campaign_id"}],
  "dimensions": cat("campaign_name", "objective", "channel_id", "channel_name", "channel_class")},
 {"name": "sessions", "model": "ref('fct_sessions')", "description": "Web sessions with funnel steps and conversion.",
  "defaults": {"agg_time_dimension": "started_date"},
  "entities": [{"name": "session", "type": "primary", "expr": "session_id"}, {"name": "customer", "type": "foreign", "expr": "customer_id"},
               {"name": "campaign", "type": "foreign", "expr": "campaign_id"}],
  "dimensions": [tday("started_date", "Session start date (Berlin).")]
     + cat("device", "landing_page", "identity_mode", "is_known_customer", "channel_class", "is_email_click_session")
     + [{"name": "session_channel_id", "type": "categorical", "expr": "channel_id"}],
  "measures": [
     m("sessions", "count", "session_id", "Web sessions."),
     m("sessions_with_add_to_cart", "sum", when("reached_add_to_cart", 1), "Sessions that added to cart."),
     m("sessions_with_checkout", "sum", when("reached_begin_checkout", 1), "Sessions that began checkout."),
     m("sessions_with_payment_failure", "sum", when("had_payment_failure", 1), "Sessions with a failed payment."),
     m("converted_sessions", "sum", when("converted", 1), "Sessions that produced a demand order."),
  ]},
 {"name": "marketing_daily", "model": "ref('fct_marketing_daily')", "description": "Campaign x day spend and attributed results. Never add attribution models together.",
  "defaults": {"agg_time_dimension": "activity_date"},
  "entities": [{"name": "campaign_day", "type": "primary", "expr": "campaign_day_key"}, {"name": "campaign", "type": "foreign", "expr": "campaign_id"}],
  "dimensions": [tday("activity_date", "Spend date; attributed results are dated on the order date.")],
  "measures": [
     m("marketing_spend", "sum", "spend_eur", "Campaign spend on its spend date (EUR). Same total as marketing_cost, different timing."),
     m("impressions", "sum", "impressions", "Ad impressions (not every cost row is an auction)."),
     m("clicks", "sum", "clicks", "Ad clicks."),
     m("campaign_sessions", "sum", "sessions", "Sessions tagged with the campaign."),
  ] + [x for mod in ["first_touch", "last_touch", "linear"] for x in [
     m(f"{mod}_orders", "sum", f"{mod}_orders", f"Paid orders attributed ({mod.replace('_',' ')})."),
     m(f"{mod}_booked_merchandise", "sum", f"{mod}_booked_merchandise_eur", f"Booked net merchandise attributed ({mod.replace('_',' ')}, EUR)."),
     m(f"{mod}_net_revenue", "sum", f"{mod}_net_revenue_eur", f"Realised net revenue attributed ({mod.replace('_',' ')}, EUR)."),
     m(f"{mod}_contribution", "sum", f"{mod}_contribution_eur", f"Realised contribution before marketing attributed ({mod.replace('_',' ')}, EUR)."),
  ]]},
 {"name": "email_messages", "model": "ref('fct_email_messages')", "description": "Email messages. Rate measures exclude Triggered_visit (logged only when clicked).",
  "defaults": {"agg_time_dimension": "sent_on"},
  "entities": [{"name": "message", "type": "primary", "expr": "message_id"}, {"name": "customer", "type": "foreign", "expr": "customer_id"}, {"name": "campaign", "type": "foreign", "expr": "campaign_id"}],
  "dimensions": [tday("sent_on", "Send date.")] + cat("message_purpose", "delivery_status", "opted_in_at_send"),
  "measures": [
     m("emails_sent", "count", "message_id", "All messages sent."),
     m("emails_delivered", "sum", when("is_delivered and message_purpose != 'Triggered_visit'", 1), "Delivered newsletter/offer emails."),
     m("emails_opened", "sum", when("was_opened and message_purpose != 'Triggered_visit'", 1), "Opened newsletter/offer emails."),
     m("emails_clicked", "sum", when("was_clicked and message_purpose != 'Triggered_visit'", 1), "Clicked newsletter/offer emails."),
     m("emails_sent_without_opt_in", "sum", when("sent_without_opt_in", 1), "Messages sent to customers not opted in at send time."),
     m("email_click_orders", "sum", "click_orders", "Demand orders from email-click sessions."),
     m("email_click_net_revenue", "sum", "click_net_revenue_eur", "Net revenue of orders from email-click sessions (EUR)."),
  ]},
 {"name": "experiment_assignments", "model": "ref('fct_experiment_assignments')", "description": "Experiment assignments. Compare variants per assigned customer.",
  "defaults": {"agg_time_dimension": "assigned_on"},
  "entities": [{"name": "assignment", "type": "primary", "expr": "assignment_id"}, {"name": "customer", "type": "foreign", "expr": "customer_id"}],
  "dimensions": [tday("assigned_on", "Assignment date.")] + cat("experiment_name", "variant", "is_treatment", "is_return_matured"),
  "measures": [
     m("assignments", "count", "assignment_id", "Assigned customers."),
     m("converted_assignments", "sum", when("converted_in_window", 1), "Assigned customers who bought in the window."),
     m("experiment_primary_outcome", "sum", "primary_outcome_eur", "Net merchandise booked in the window (EUR)."),
     m("matured_assignments", "sum", when("is_return_matured", 1), "Assignments with a matured (90-day) return-adjusted outcome."),
     m("experiment_return_adjusted_outcome", "sum", "coalesce(return_adjusted_outcome_eur, 0)", "Return-adjusted net merchandise revenue, matured only (EUR)."),
  ]},
 {"name": "inventory_daily", "model": "ref('fct_inventory_daily')", "description": "Daily stock snapshot per product and warehouse.",
  "defaults": {"agg_time_dimension": "inventory_day"},
  "entities": [{"name": "inventory_snapshot", "type": "primary", "expr": "inventory_day_id"}, {"name": "product", "type": "foreign", "expr": "product_id"}],
  "dimensions": [dict(tday("inventory_day", "Stock date."), expr="day")] + cat("warehouse_id", "is_stockout", "is_below_reorder_point"),
  "measures": [
     m("stock_value", "sum", "closing_stock_value_eur", "Closing stock at standard landed cost (EUR). Snapshot: last day of the period.",
       non_additive_dimension={"name": "inventory_day", "window_choice": "max"}),
     m("stock_units", "sum", "closing_units", "Closing stock units. Snapshot: last day of the period.",
       non_additive_dimension={"name": "inventory_day", "window_choice": "max"}),
     m("product_days", "count", "inventory_day_id", "Product-warehouse-days observed."),
     m("stockout_days", "sum", when("is_stockout", 1), "Product-days with zero closing stock."),
     m("below_reorder_days", "sum", when("is_below_reorder_point", 1), "Product-days below the reorder point (50 units)."),
  ]},
 {"name": "plan_vs_actual", "model": "ref('fct_plan_vs_actual')", "description": "Category x month B2C actuals vs budget.",
  "defaults": {"agg_time_dimension": "plan_month"},
  "entities": [{"name": "category_month", "type": "primary", "expr": "category_month_key"}],
  "dimensions": [dict(tday("plan_month", "Calendar month.", "month"), expr="month")] + cat("category_name", "planning_version_id", "period_role", "plan_basis"),
  "measures": [
     m("actual_net_merchandise_revenue", "sum", "coalesce(actual_net_merchandise_revenue_eur, 0)", "Recognized merchandise revenue net of returns (EUR)."),
     m("plan_net_merchandise_revenue", "sum", "coalesce(plan_net_merchandise_revenue_eur, 0)", "Budgeted net merchandise revenue, all budget months incl. future (EUR)."),
     m("plan_net_merchandise_revenue_to_date", "sum", when("period_role = 'historical_scenario'", "coalesce(plan_net_merchandise_revenue_eur, 0)"), "Budgeted net merchandise revenue for months that have actuals (EUR)."),
     m("plan_contribution_before_marketing_to_date", "sum", when("period_role = 'historical_scenario'", "coalesce(plan_contribution_before_marketing_eur, 0)"), "Budgeted contribution for months that have actuals (EUR)."),
     m("actual_contribution_before_marketing", "sum", "coalesce(actual_contribution_before_marketing_eur, 0)", "Actual contribution before marketing (EUR)."),
     m("plan_contribution_before_marketing", "sum", "coalesce(plan_contribution_before_marketing_eur, 0)", "Budgeted contribution before marketing (EUR)."),
  ]},
 {"name": "b2b_orders", "model": "ref('fct_b2b_orders')", "description": "B2B orders (separate from B2C).",
  "defaults": {"agg_time_dimension": "b2b_ordered_on"},
  "entities": [{"name": "b2b_order", "type": "primary", "expr": "order_id"}, {"name": "b2b_opportunity", "type": "foreign", "expr": "opportunity_id"}],
  "dimensions": [dict(tday("b2b_ordered_on", "B2B order date."), expr="ordered_on")] + cat("sector", "region", "fulfillment_status", "payment_status", "is_cancelled"),
  "measures": [
     m("b2b_orders", "count", "order_id", "B2B orders."),
     m("b2b_net_revenue", "sum", "net_revenue_eur", "B2B delivered net revenue after returns (EUR)."),
     m("b2b_contribution", "sum", "contribution_eur", "B2B contribution (EUR)."),
  ]},
 {"name": "b2b_pipeline", "model": "ref('fct_b2b_pipeline')", "description": "B2B opportunities.",
  "defaults": {"agg_time_dimension": "opportunity_created_on"},
  "entities": [{"name": "b2b_opportunity", "type": "primary", "expr": "opportunity_id"}],
  "dimensions": [dict(tday("opportunity_created_on", "Opportunity creation date."), expr="created_on")] + cat("stage", "owner", "source", "account_status"),
  "measures": [
     m("opportunities", "count", "opportunity_id", "B2B opportunities."),
     m("won_opportunities", "sum", when("is_won", 1), "Won opportunities."),
     m("closed_opportunities", "sum", when("is_won or is_lost", 1), "Won or lost opportunities."),
     m("open_weighted_pipeline", "sum", when("is_open", "coalesce(weighted_value_eur, 0)"), "Expected value x win probability of open opportunities (EUR)."),
  ]},
]

def simple(name, label, measure, desc): return {"name": name, "label": label, "description": desc, "type": "simple", "type_params": {"measure": measure}}
def ratio(name, label, num, den, desc): return {"name": name, "label": label, "description": desc, "type": "ratio", "type_params": {"numerator": num, "denominator": den}}
def derived(name, label, expr, metrics, desc): return {"name": name, "label": label, "description": desc, "type": "derived", "type_params": {"expr": expr, "metrics": [{"name": x} for x in metrics]}}

METRICS = [
 # sales & profitability
 simple("orders", "Orders", "demand_orders", "Paid, non-cancelled orders."),
 simple("new_customers", "New customers", "first_orders", "Customers placing their first demand order."),
 simple("booked_net_merchandise", "Booked net merchandise", "booked_net_merchandise", "Checkout value of demand orders after discounts, before returns (demand view)."),
 simple("net_revenue", "Net revenue", "net_revenue", "Revenue recognized on delivery, net of returns (merch + shipping)."),
 simple("gross_profit", "Gross profit", "gross_profit", "Net revenue - net product cost."),
 simple("contribution_before_marketing", "Contribution before marketing", "contribution_before_marketing", "Gross profit - fulfillment, payment fees, return processing."),
 simple("marketing_cost", "Marketing cost", "marketing_cost", "Campaign spend allocated to orders, dated on the order."),
 simple("contribution_after_marketing", "Contribution after marketing", "contribution_after_marketing", "Contribution before marketing - marketing cost. Excludes payroll, rent, tax."),
 ratio("average_order_value", "Average order value", "booked_net_merchandise", "demand_orders", "Booked net merchandise per demand order."),
 ratio("gross_margin_pct", "Gross margin %", "gross_profit", "net_revenue", "Gross profit / net revenue."),
 ratio("contribution_margin_before_marketing_pct", "Contribution margin before marketing %", "contribution_before_marketing", "net_revenue", "Contribution before marketing / net revenue."),
 ratio("contribution_margin_after_marketing_pct", "Contribution margin after marketing %", "contribution_after_marketing", "net_revenue", "Contribution after marketing / net revenue."),
 ratio("return_order_rate", "Order return rate", "orders_with_return", "demand_orders", "Share of demand orders with a return."),
 ratio("revenue_return_rate", "Revenue return rate", "merchandise_returns", "gross_merchandise_revenue", "Merchandise credited back / gross merchandise revenue."),
 ratio("discount_rate", "Discount rate", "discount_amount", "booked_net_merchandise", "Discounts / booked net merchandise on demand orders."),
 ratio("customer_acquisition_cost", "CAC", "acquisition_marketing_cost", "first_orders", "Marketing allocated to first paid checkouts / new customers."),
 # product
 simple("units_sold", "Units sold", "units_sold", "Units on demand orders."),
 ratio("unit_return_rate", "Unit return rate", "units_returned", "units_shipped", "Units received back / units shipped."),
 ratio("item_contribution_margin_after_marketing_pct", "Item contribution margin after marketing %", "item_contribution_after_marketing", "item_net_revenue", "Use with product/category dimensions."),
 ratio("restock_rate", "Restock rate", "units_restocked", "units_returned", "Returned units put back into sellable stock."),
 # customers
 ratio("repeat_customer_rate", "Repeat customer rate", "repeat_buyers", "buyers", "Buyers with 2+ demand orders / buyers."),
 # funnel
 simple("sessions", "Sessions", "sessions", "Web sessions."),
 ratio("session_conversion_rate", "Session conversion rate", "converted_sessions", "sessions", "Sessions producing a demand order / sessions."),
 ratio("add_to_cart_rate", "Add-to-cart rate", "sessions_with_add_to_cart", "sessions", "Sessions adding to cart / sessions."),
 ratio("checkout_rate", "Checkout rate", "sessions_with_checkout", "sessions", "Sessions beginning checkout / sessions."),
 ratio("checkout_completion_rate", "Checkout completion rate", "converted_sessions", "sessions_with_checkout", "Converted / sessions that began checkout."),
 # marketing
 simple("marketing_spend", "Marketing spend", "marketing_spend", "Campaign spend on its spend date."),
 ratio("cost_per_click", "CPC", "marketing_spend", "clicks", "Spend / clicks."),
 ratio("click_through_rate", "CTR", "clicks", "impressions", "Clicks / impressions."),
 ratio("roas_last_touch", "ROAS (last touch, realised)", "last_touch_net_revenue", "marketing_spend", "Attributed realised net revenue / spend. Default ROAS."),
 ratio("roas_first_touch", "ROAS (first touch, realised)", "first_touch_net_revenue", "marketing_spend", "Attributed realised net revenue / spend."),
 ratio("roas_linear", "ROAS (linear, realised)", "linear_net_revenue", "marketing_spend", "Attributed realised net revenue / spend."),
 ratio("booked_roas_last_touch", "Booked ROAS (last touch)", "last_touch_booked_merchandise", "marketing_spend", "Booked merchandise at paid checkout / spend (source basis, before returns)."),
 ratio("contribution_roas_last_touch", "Contribution ROAS (last touch)", "last_touch_contribution", "marketing_spend", "Attributed contribution before marketing / spend; > 1 means campaigns pay back."),
 # crm
 ratio("email_open_rate", "Email open rate", "emails_opened", "emails_delivered", "Opened / delivered (newsletter and offers)."),
 ratio("email_click_rate", "Email click rate", "emails_clicked", "emails_delivered", "Clicked / delivered (newsletter and offers)."),
 simple("emails_sent_without_opt_in", "Emails sent without opt-in", "emails_sent_without_opt_in", "Compliance check; should be 0."),
 ratio("experiment_outcome_per_customer", "Outcome per assigned customer", "experiment_primary_outcome", "assignments", "Window net merchandise per assigned customer; compare by variant."),
 ratio("experiment_conversion_rate", "Experiment conversion rate", "converted_assignments", "assignments", "Assigned customers who bought in the window."),
 ratio("experiment_return_adjusted_outcome_per_customer", "Return-adjusted outcome per customer", "experiment_return_adjusted_outcome", "matured_assignments", "Matured assignments only."),
 # inventory
 simple("stock_value", "Stock value", "stock_value", "Closing stock at landed cost on the last day of the period."),
 ratio("stockout_rate", "Stock-out rate", "stockout_days", "product_days", "Share of product-days with zero stock."),
 # planning
 simple("actual_net_merchandise_revenue", "Actual net merchandise revenue", "actual_net_merchandise_revenue", "B2C, recognition basis."),
 simple("plan_net_merchandise_revenue", "Plan net merchandise revenue (full)", "plan_net_merchandise_revenue", "Budget of the covering planning version, including future months."),
 simple("plan_net_merchandise_revenue_to_date", "Plan net merchandise revenue (to date)", "plan_net_merchandise_revenue_to_date", "Budget for months that have actuals; compare actuals with this."),
 ratio("plan_attainment", "Plan attainment", "actual_net_merchandise_revenue", "plan_net_merchandise_revenue_to_date", "Actual / plan net merchandise revenue, months with actuals only."),
 simple("actual_contribution_vs_plan_base", "Actual contribution before marketing (plan basis)", "actual_contribution_before_marketing", "Actuals in the plan's grain."),
 simple("plan_contribution_before_marketing", "Plan contribution before marketing (full)", "plan_contribution_before_marketing", "Budgeted contribution, including future months."),
 derived("net_merchandise_revenue_variance", "Net merchandise revenue variance", "actual_net_merchandise_revenue - plan_net_merchandise_revenue_to_date",
         ["actual_net_merchandise_revenue", "plan_net_merchandise_revenue_to_date"], "Actual - plan for months with actuals (EUR)."),
 derived("contribution_variance", "Contribution variance", "actual_contribution_vs_plan_base - plan_contribution_before_marketing_to_date",
         ["actual_contribution_vs_plan_base", "plan_contribution_before_marketing_to_date"], "Actual - plan contribution before marketing, months with actuals (EUR)."),
 # b2b
 simple("b2b_net_revenue", "B2B net revenue", "b2b_net_revenue", "Delivered B2B revenue after returns."),
 simple("b2b_contribution", "B2B contribution", "b2b_contribution", "B2B revenue - product cost - fulfillment, fees, return processing."),
 simple("open_weighted_pipeline", "Open weighted pipeline", "open_weighted_pipeline", "Open opportunities x win probability."),
 ratio("b2b_win_rate", "B2B win rate", "won_opportunities", "closed_opportunities", "Won / (won + lost)."),
]

# Ratio/derived metrics reference metrics, so every measure also gets a base simple metric of the same name
# (tier: base). Curated business metrics above are tier: core.
for x in METRICS: x["config"] = {"meta": {"tier": "core"}}
names = {x["name"] for x in METRICS}
for sm in SM:
    for ms in sm.get("measures", []):
        if ms["name"] not in names:
            METRICS.append({"name": ms["name"], "label": ms["name"].replace("_", " ").capitalize(), "description": ms["description"],
                            "type": "simple", "type_params": {"measure": ms["name"]}, "config": {"meta": {"tier": "base"}}})
            names.add(ms["name"])

class D(yaml.SafeDumper): pass
D.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s))
hdr = "# Generated by scripts/gen_semantic.py - edit the generator, not this file.\n"
open("models/semantic/_semantic_models.yml", "w").write(hdr + yaml.dump({"semantic_models": SM}, Dumper=D, sort_keys=False, width=200))
open("models/semantic/_metrics.yml", "w").write(hdr + yaml.dump({"metrics": METRICS}, Dumper=D, sort_keys=False, width=200))
print(len(SM), "semantic models,", sum(len(s.get("measures", [])) for s in SM), "measures,", len(METRICS), "metrics")
