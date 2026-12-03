"""Shared column glossary: one definition per column name, used to document every layer.

Lookup order in describe():
  1. TABLE_COLUMNS["<table>.<column>"]  names that mean different things in different tables (status, method, ...)
  2. METRIC_COLUMNS["<column>"]         business definitions of analytics columns (P&L ladder, flags, attribution)
  3. COLUMNS["<column>"]                business definition, unit-free (the same name means the same thing everywhere)
  4. MONEY[<base>] for <base>_cents / <base>_eur, then naming rules                       _id, _cents, _eur, _at, _on, flags, counts, ...
Used by scripts/gen_staging.py (sources + staging) and scripts/gen_column_docs.py (intermediate + marts).
"""
import re

# ------------------------------------------------------------------------------------------------ table-specific
TABLE_COLUMNS = {
    # statuses / types
    "orders.status": "Current order status: Pending_payment, Paid, In_transit, Delivered, Partially_returned or Cancelled.",
    "order_status_events.status": "Order status entered by this event.",
    "order_status_events.reason": "Why the order entered this status.",
    "returns.status": "Return status: Requested, Received or Refunded.",
    "returns.reason": "Customer-stated return reason.",
    "refunds.reason": "Why the refund was issued (cancellation before fulfillment or approved return).",
    "refunds.refund_type": "Cancellation or Return.",
    "b2b_accounts.status": "Customer (has ordered) or Prospect.",
    "b2b_activities.status": "Activity state: Draft_only (prepared, not sent) or Blocked (suppressed contact).",
    "b2b_quotes.status": "Quote state: Draft, Approved, Held_stock, Accepted, Rejected or Expired.",
    "b2b_quotes.approval": "Internal approval state of the quote (demo_approved or pending).",
    "b2b_quotes.version": "Quote version; a re-issued quote gets a new quote_id with a higher version.",
    "b2b_opportunities.stage": "Pipeline stage: Prospect, Qualified, Proposal, Won or Lost.",
    "b2b_opportunities.source": "Lead source of the opportunity.",
    "b2b_opportunities.owner": "Sales owner of the opportunity.",
    "b2b_activities.source": "System that created the activity.",
    "b2b_contacts.role": "Contact's role at the account.",
    "b2b_contacts.confidence": "Confidence that the contact details are correct (0-1).",
    "b2b_orders.scenario_case": "Demo scenario the order illustrates (Delivered, In_transit, Full_return_settled, ...).",
    "web_events.source": "Capture side: browser or server.",
    "payments.method": "Payment method: Card, Wallet or Bank debit.",
    "marketing_attribution.model": "Attribution model: First_touch, Last_touch or Linear.",
    "marketing_attribution.weight": "Share of the order credited to this touch under the model (weights per order and model sum to 1).",
    "marketing_cost_allocations.method": "How campaign cost was allocated to orders.",
    "order_cost_allocations.method": "How order-level cost was split across order items.",
    "planning_versions.method": "How the budget version was derived.",
    "price_history.reason": "Why the price changed.",
    "category_budget.basis": "Assumption behind the budget figure.",
    "cost_history.basis": "Costing basis (standard landed cost, not FIFO).",
    "company.origin": "Data origin of the dataset (wholly synthetic).",
    "company.cutoff_on": "Data cutoff: last day with observed B2C activity.",
    "commerce_ledger.component": "P&L component: MERCH_REVENUE, PRODUCT_COGS, COGS_RECOVERY, FULFILLMENT, PAYMENT_FEES or MARKETING.",
    "commerce_ledger.source_type": "Kind of business document behind the entry (delivery, return, payment, ...).",
    "commerce_ledger.source_id": "Identifier of the business document behind the entry (shipment, credit note, payment, ...).",
    "inventory_movements.source_type": "Document behind the movement: inventory_receipt, shipment_item or return_item.",
    "inventory_movements.source_id": "Identifier of the receipt, shipment item or return item behind the movement.",
    "b2b_commercial_events.source_id": "Identifier of the B2B order or order line the event belongs to.",
    "b2b_commercial_events.event_type": "Business event: Quote_issued, Payment_capture, Dispatch, Delivery, Return_received, ...",
    "b2b_commercial_events.amount_cents": "Amount of the event in integer EUR cents, positive (meaning depends on event_type; NULL for non-monetary events).",
    "experiments.horizon_end": "Last day of the experiment outcome window.",
    "experiments.assigned_on": "Date customers were assigned to the experiment arms.",
    "scenario_rules.rule_text": "The rule or assumption in plain language.",
    "scenario_rules.basis": "Why the rule holds (its basis).",
    "scenario_rules.domain": "Business domain the rule applies to.",
    "scenario_rules.rule_type": "Kind of rule (e.g. scenario_assumption).",
    "source_systems.scope_description": "Which entities the source system exports.",
    "source_systems.origin": "Data origin (synthetic).",
}

# ------------------------------------------------------------------------------------------------ column glossary
COLUMNS = {
    # identity / customers
    "customer_name": "Customer full name (synthetic). Personal data.",
    "contact_name": "Contact full name (synthetic). Personal data.",
    "email": "Email address (synthetic). Personal data.",
    "anonymous_visitor_id": "Cookie-level visitor identifier for sessions without a logged-in customer.",
    "identity_mode": "known_registered (logged-in customer) or anonymous_unlinked.",
    "first_seen_on": "Date the customer was first seen (registration).",
    "preferred_category_id": "Category the customer prefers (foreign key to categories).",
    "initial_channel_id": "Marketing channel that acquired the customer (foreign key to channels).",
    "email_opt_in": "Customer is opted in to marketing email.",
    "consent": "Contact has given marketing consent.",
    "consent_checked": "Consent was checked before the activity.",
    "suppressed": "Contact is on the suppression list (must not be contacted).",
    "suppression_checked": "Suppression list was checked before the activity.",
    "verified": "Contact details have been verified.",
    "lawful_basis": "GDPR lawful basis for processing the contact.",
    "country": "Country (ISO code).",
    "region": "Sales region.",
    "sector": "Industry sector of the account.",
    "account_name": "B2B account (company) name.",
    # product / catalogue
    "sku": "Stock-keeping unit code.",
    "brand": "Product brand.",
    "product_name": "Product name.",
    "category_name": "Product category name.",
    "supplier_name": "Supplier name.",
    "company_name": "Company (retailer) name.",
    "business_model": "Company business model.",
    "currency": "Currency code (always EUR).",
    "base_price_cents": "List price at launch in integer EUR cents.",
    "base_landed_cost_cents": "Standard landed cost at launch in integer EUR cents.",
    "unit_price_cents": "Price per unit in integer EUR cents.",
    "unit_cost_cents": "Cost per unit in integer EUR cents.",
    "unit_landed_cost_cents": "Standard landed cost per unit in integer EUR cents.",
    "lead_time_days": "Supplier replenishment lead time (days).",
    "valid_from": "First day the value applies (inclusive).",
    "valid_to": "Last day the value applies (inclusive); NULL while current.",
    # web / marketing
    "landing_page": "First page of the session.",
    "device": "Device type: desktop, mobile or tablet.",
    "utm_campaign": "UTM campaign tag that identifies the campaign in URLs.",
    "channel_class": "Channel family: paid, crm, content, partner or direct.",
    "assumed_conversion": "Scenario assumption: session conversion rate of the channel.",
    "assumed_monthly_growth": "Scenario assumption: monthly growth rate.",
    "assumed_return_rate": "Scenario assumption: share of items returned.",
    "impressions": "Ad impressions (count).",
    "clicks": "Ad clicks (count).",
    "objective": "Campaign objective.",
    "cost_scope": "What the spend figure covers.",
    "allocation_class": "First_paid_checkout or Repeat_paid_checkout: whether the allocated checkout was the customer's first paid one.",
    "message_purpose": "Why the email was sent: Newsletter, Triggered_visit or Experiment_offer.",
    "event_name": "Web event name in the shared schema (session_start, view_item, add_to_cart, begin_checkout, payment_failed, order_confirmed).",
    "transaction_id": "Order identifier carried by the order_confirmed web event (matches orders.order_id).",
    "capture_channel": "How the event was captured (browser, server or ga4_web).",
    "payload_json": "Event payload as JSON.",
    "data_source": "synthetic or ga4.",
    # experiment
    "variant": "Experiment arm the customer was assigned to.",
    "allocation_probability": "Probability of assignment to the variant (0-1).",
    "eligibility_rule": "Who was eligible.",
    "primary_outcome": "Primary outcome metric of the experiment.",
    "experiment_name": "Experiment name.",
    # orders / payments / logistics
    "attempt_number": "Sequence of the payment attempt within the order (1 = first).",
    "outcome": "Successful or Failed.",
    "failure_reason": "Why the payment attempt failed; NULL when successful.",
    "carrier": "Parcel carrier.",
    "delivery_status": "Parcel delivery state.",
    "fulfillment_status": "Fulfillment state of the order.",
    "payment_status": "Payment state of the order.",
    "return_status": "Return state of the order.",
    "condition": "Condition of the returned item on receipt.",
    "movement_type": "Receipt, Shipment or Return_restock.",
    "receipt_type": "Initial_stock or Scheduled_replenishment.",
    "quantity_delta": "Signed stock change: positive in, negative out (units).",
    "event_sequence": "Order of the event within the B2B event stream.",
    "stage_history_json": "Stage changes of the opportunity over time, as JSON.",
    "win_probability": "Probability of winning the opportunity (0-1).",
    "loss_reason": "Why the opportunity was lost.",
    "stock_eligible": "Enough available stock to fulfil the quote line when quoted.",
    "acceptance_stock_eligible": "Enough available stock to fulfil the quote line when the quote was accepted.",
    "available_stock_asof": "Date the available-stock figure on the quote refers to.",
    "human_approval": "Human approval state of the drafted activity (all pending in the demo).",
    "execution_id": "Identifier of the automation run that drafted the activity.",
    "provenance": "Data provenance tag (synthetic_demo).",
    "activity_type": "Kind of sales activity.",
    # planning / calendar
    "period_role": "historical_scenario for months with actuals, future_budget for budget-only months.",
    "planning_version_id": "Budget version whose horizon covers the month (one per year).",
    "horizon_start": "First month the budget version covers.",
    "horizon_end": "Last month the budget version covers.",
    "data_cutoff": "Last actuals date available when the budget version was made.",
    "month": "First day of the month.",
    "month_end": "Last day of the month.",
    "days": "Number of days in the month.",
    "day": "Calendar day.",
    # misc
    "confidence": "Confidence score (0-1).",
    "weight": "Weight (0-1).",
    "version": "Version number.",
    "reason": "Reason.",
    "method": "Method used.",
    "basis": "Basis of the figure.",
    "component": "Component.",
    "origin": "Origin.",
    "source": "Source.",
    "status": "Lifecycle status.",
    "data_source": "synthetic or ga4.",
}

# Money: unit-free meaning of <base>_cents / <base>_eur. Units are added by the rules below.
MONEY = {
    "amount": "Amount",
    "attributed_merchandise": "Booked net merchandise credited to the campaign touch",
    "base_landed_cost": "Standard landed cost at launch",
    "base_price": "List price at launch",
    "budget": "Budget",
    "cancellation_refund": "Cash refunded because the order was cancelled",
    "carrier": "Carrier (shipping) cost",
    "cash_refund": "Cash refunded for returns",
    "contribution_before_marketing": "Contribution before marketing: gross profit minus variable costs",
    "cost": "Cost",
    "delivered_net_amount": "Net amount of delivered goods",
    "discount": "Discount granted",
    "expected_contribution": "Expected contribution at quote time",
    "expected_fulfillment": "Expected fulfillment cost at quote time",
    "expected_payment_fee": "Expected payment fee at quote time",
    "expected_value": "Expected value of the opportunity",
    "fulfillment": "Fulfillment cost (carrier, pick & pack, packaging)",
    "merchandise": "Merchandise value",
    "merchandise_list": "Merchandise value at list price before discounts",
    "merchandise_net": "Merchandise value after discounts (booked at checkout)",
    "net_amount": "Net amount after discounts",
    "net_merchandise_revenue": "Net merchandise revenue",
    "packaging": "Packaging cost",
    "payment_fee": "Payment processing fee",
    "pick_pack": "Pick & pack cost",
    "processing_cost": "Cost of processing the return",
    "processing_fee": "Payment provider processing fee",
    "recoverable_cost": "Product cost recoverable because the returned item can be resold",
    "refund_due": "Refund owed to the customer",
    "return_credit": "Credit issued for returned goods",
    "return_processing": "Return processing cost",
    "shipping": "Shipping amount",
    "shipping_charge": "Shipping charged to the customer",
    "shipping_credit": "Shipping credited back on return",
    "spend": "Marketing spend",
    "total": "Total (net merchandise + shipping)",
    "unit_cost": "Cost per unit",
    "unit_landed_cost": "Standard landed cost per unit",
    "unit_price": "Price per unit",
}

# <word>_at / <word>_on: how to say "when" for the verb.
EVENT_VERBS = {
    "placed": "was placed", "created": "was created", "started": "started", "ended": "ended", "occurred": "occurred",
    "evaluated": "was evaluated", "accepted": "was accepted", "added": "was added", "assigned": "was assigned",
    "attempted": "was attempted", "cancelled": "was cancelled", "captured": "was captured", "closed": "was closed",
    "delivered": "was delivered", "issued": "was issued", "launched": "was launched", "ordered": "was ordered",
    "qualified": "was qualified", "received": "was received", "recognized": "was recognized", "refunded": "was refunded",
    "requested": "was requested", "returned": "was returned", "sent": "was sent", "shipped": "was shipped",
    "incurred": "was incurred", "ends": "ends", "starts": "starts", "start": "starts", "expires": "expires",
}
SPECIAL_DATES = {"spend_on": "Day the spend applies to (Berlin).", "promised_delivery_on": "Delivery date promised to the customer (Berlin).",
                 "reservation_expires_on": "Date the stock reservation expires (Berlin)."}

# Business definitions of analytics columns (mostly marts). Exact names, so units are part of the text.
METRIC_COLUMNS = {
    # P&L ladder (marts: costs and deductions are positive EUR)
    "gross_merchandise_revenue_eur": "Merchandise revenue recognized on parcel delivery, before returns (EUR).",
    "merchandise_returns_eur": "Merchandise credited back to customers on returns (EUR, positive = deduction).",
    "shipping_revenue_eur": "Shipping charge recognized on final delivery (EUR).",
    "shipping_returns_eur": "Shipping credited back on returns (EUR, positive = deduction).",
    "net_revenue_eur": "Recognized revenue net of returns: merchandise + shipping - return credits (EUR).",
    "product_cost_eur": "Standard landed cost of delivered goods (EUR).",
    "cost_recovery_eur": "Product cost recovered from resellable returns (EUR, reduces cost).",
    "supplier_funding_eur": "Vendor funding of promotions, net of reversals on returns (EUR, reduces cost).",
    "net_product_cost_eur": "Product cost - cost recovery - supplier funding (EUR).",
    "gross_profit_eur": "Net revenue - net product cost (EUR).",
    "fulfillment_cost_eur": "Carrier, pick & pack and packaging cost (EUR).",
    "payment_fee_eur": "Payment processing fee; also charged on cancelled orders (EUR).",
    "return_processing_cost_eur": "Cost of handling returns (EUR).",
    "variable_cost_eur": "Fulfillment + payment fee + return processing (EUR).",
    "contribution_before_marketing_eur": "Gross profit - variable cost (EUR).",
    "marketing_cost_eur": "Campaign spend allocated by booked value, dated on the order (EUR).",
    "contribution_after_marketing_eur": "Contribution before marketing - marketing cost. Excludes payroll, rent, tax (EUR).",
    "booked_net_merchandise_eur": "Net merchandise value at checkout after discounts, before returns (demand view, EUR).",
    "merchandise_list_eur": "Merchandise value at list price before discounts (EUR).",
    "booked_total_eur": "Order total at checkout: net merchandise + shipping charge (EUR).",
    "captured_eur": "Amount captured by the payment provider (EUR).",
    "refunded_eur": "Cash refunded for returns or cancellation (EUR).",
    "discount_eur": "Discount granted (EUR).",
    "shipping_charge_eur": "Shipping charged to the customer at checkout (EUR).",
    # flags
    "is_demand_order": "True when the order was paid and not cancelled. Use for order counts and AOV.",
    "is_pending_payment": "True when no payment was ever captured (status Pending_payment).",
    "is_cancelled": "True when the order was cancelled before shipment.",
    "is_paid": "True when a payment was captured.",
    "has_recognized_revenue": "True when any merchandise revenue has been recognized (at least one parcel delivered).",
    "has_return": "True when the order has a return (RMA).",
    "is_first_order": "True for the customer's first demand order.",
    "acquisition_class": "First_paid_checkout or Repeat_paid_checkout, from the marketing allocation.",
    "checkout_campaign_id": "Campaign of the checkout session, used to allocate marketing cost.",
    "customer_order_number": "Sequence of this demand order within the customer's history (1 = first).",
    "cohort_month": "Month of the customer's first demand order.",
    "converted": "True when the session produced a demand order.",
    "placed_order": "True when the session produced any order (any status).",
    "is_converted": "True when an order references the cart.",
    "is_abandoned": "True when no order references the cart.",
    "is_demand_converted": "True when the cart's order was paid and not cancelled.",
    "is_on_time": "True when the parcel was delivered on or before the promised date.",
    "is_late": "True when the parcel was delivered after the promised date.",
    "is_recovered_failure": "True for a failed attempt whose order was paid by a later attempt.",
    "is_return_matured": "True when return_maturity_days (90) have passed since the experiment window (return-adjusted outcome is final).",
    "is_stockout": "True when closing stock is zero.",
    "is_below_reorder_point": "True when closing stock is below the reorder point (var reorder_point_units, 50 units).",
    "sent_without_opt_in": "True when the customer was not opted in at send time (compliance check).",
    "is_server_side": "True for events captured server-side (no browser session).",
    "is_treatment": "True for the offer group, false for the holdout.",
    "is_within_data": "True for days on or before the data cutoff (2026-09-30).",
    # metrics-like
    "primary_outcome_eur": "Net merchandise booked on demand orders in the experiment window (EUR).",
    "return_adjusted_outcome_eur": "Ledger net merchandise revenue of window orders after returns; NULL until matured (EUR).",
    "weighted_value_eur": "Expected value x win probability; NULL where the source has no probability (EUR).",
    "cart_value_eur": "Cart value at the list price valid on the day each item was added (EUR estimate).",
    "closing_stock_value_eur": "Closing stock x standard landed cost (EUR). Snapshot: do not sum across days.",
    "avg_daily_shipped_units": "Average units shipped per day over the trailing window (var days_of_cover_window_days, 28 days).",
    "days_of_cover": "Closing units / avg_daily_shipped_units; NULL when nothing shipped.",
    "spend_eur": "Campaign spend on the spend day (EUR).",
    "change_type": "Initial, Opt_in, Opt_out or Unchanged versus the previous consent state.",
    "period_role": "historical_scenario for months with actuals, future_budget for budget-only months.",
    "planning_version_id": "Budget version whose horizon covers the month (one per year).",
    "quantity_delta": "Signed stock change: positive in, negative out.",
    "status": "Lifecycle status.",
    "data_source": "synthetic or ga4.",
    "capture_channel": "How the event was captured (browser, server or ga4_web).",
    "identity_mode": "known_registered (logged-in customer) or anonymous_unlinked.",
    "win_probability": "Probability of winning the opportunity (0-1).",
    "allocation_probability": "Probability of assignment to the variant (0-1).",
    "unit_margin_rate": "(List price - landed cost) / list price.",
    "current_unit_margin_rate": "(Current price - current landed cost) / current price at the data cutoff.",
}
for m in ["first_touch", "last_touch", "linear"]:
    mm = m.replace("_", " ")
    METRIC_COLUMNS[f"{m}_orders"] = f"Paid orders attributed to the campaign ({mm}); fractional for linear."
    METRIC_COLUMNS[f"{m}_booked_merchandise_eur"] = f"Booked net merchandise at paid checkout attributed ({mm}, EUR)."
    METRIC_COLUMNS[f"{m}_net_revenue_eur"] = f"Realised ledger net revenue attributed ({mm}, EUR)."
    METRIC_COLUMNS[f"{m}_contribution_eur"] = f"Realised contribution before marketing attributed ({mm}, EUR)."
# columns added with the completed marts
METRIC_COLUMNS.update({
    "merchandise_credit_eur": "Merchandise credited on the credit note (EUR, positive).",
    "shipping_credit_eur": "Shipping credited on the credit note (EUR, positive).",
    "total_credit_eur": "Total credited: merchandise + shipping (EUR, positive).",
    "days_received_to_credit": "Days from receiving the return to issuing the credit note.",
    "is_monetary": "True when the event carries an amount.",
    "amount_eur": "Amount of the event (EUR, positive); meaning depends on event_type, NULL for non-monetary events.",
})

ENTITY_NAMES = {"b2b": "B2B", "bps": "basis points"}


def human(s): return " ".join(ENTITY_NAMES.get(w, w) for w in s.split("_"))


def event_phrase(stem, strict=False):
    """placed -> 'was placed', first_added -> 'was first added', last_shipped -> 'was last shipped'."""
    words = stem.split("_")
    verb, mods = words[-1], words[:-1]
    if verb not in EVENT_VERBS or (mods and not set(mods) <= {"first", "last", "latest", "earliest"}):
        return None if strict else human(stem)
    phrase = EVENT_VERBS[verb].split(" ")
    if mods: phrase = (phrase[:1] + mods + phrase[1:]) if phrase[0] == "was" else (mods + phrase)
    return " ".join(phrase)


def singular(table):
    """orders -> order, order_items -> order item, int_order_fulfillment -> order (intermediate: first word)."""
    if not table: return "record"
    words = table.split("_")
    if words[0] == "int": words = words[1:2]
    elif words[0] in ("stg", "fct", "dim"): words = words[1:]
    last = words[-1]
    last = last[:-3] + "y" if last.endswith("ies") else last[:-1] if last.endswith("s") and not last.endswith("ss") else last
    return human("_".join(words[:-1] + [last]))


def describe(col, dtype=None, table=None):
    """Description for column `col` (of `table`, with BigQuery type `dtype`)."""
    dtype = (dtype or "").upper()
    if table and f"{table}.{col}" in TABLE_COLUMNS: return TABLE_COLUMNS[f"{table}.{col}"]
    if col in METRIC_COLUMNS: return METRIC_COLUMNS[col]
    if col in COLUMNS: return COLUMNS[col]
    if col.startswith("string_field_"): return "Unnamed raw column (loaded without a header); renamed in staging."
    if col.endswith("_id"): return f"Identifier of the {human(col[:-3])}."
    if col.endswith("_key"): return f"Surrogate key: {human(col[:-4])}."
    ent = singular(table)
    if col.endswith("_at_local"): return f"When the {ent} {event_phrase(col[:-9])}, as Berlin local wall-clock time (DATETIME)."
    if col.endswith("_at"): return f"When the {ent} {event_phrase(col[:-3])} (timestamp, UTC)."
    if col in SPECIAL_DATES: return SPECIAL_DATES[col]
    m = re.match(r"^(\w+?)_(on|date)$", col)
    if m and event_phrase(m.group(1), strict=True): return f"Date the {ent} {event_phrase(m.group(1))} (Berlin)."
    if col.endswith("_cents"):
        base = col[:-6]
        if base in MONEY: return f"{MONEY[base]}, in integer EUR cents."
        return f"{human(base).capitalize()}, in integer EUR cents."
    if col.endswith("_eur"):
        base = col[:-4]
        if base in MONEY: return f"{MONEY[base]} (EUR)."
        return f"{human(base).capitalize()} (EUR)."
    if col.endswith("_bps"): return f"{human(col[:-4]).capitalize()} in basis points (100 bps = 1%)."
    if col.startswith(("is_", "has_", "was_", "reached_", "had_")) or dtype == "BOOL": return f"Flag: {human(col)}."
    if col.endswith(("_on", "_date")) or dtype == "DATE":
        return f"Date of {human(re.sub(r'_(on|date)$', '', col))} (Berlin)."
    if col.startswith("days_") or col.endswith("_days"): return f"{human(col).capitalize()} (days)."
    if col.endswith(("_units", "_quantity")) or col in ("units", "quantity"): return f"{human(col).capitalize()} (units)."
    if col.endswith(("_rate", "_probability")): return f"{human(col).capitalize()} (0-1)."
    if col.endswith(("_count", "_orders", "_sessions")) or col.startswith(("n_", "num_")): return f"{human(col).capitalize()} (count)."
    if col.endswith("_name"): return f"{human(col[:-5]).capitalize()} name."
    if col.endswith("_type"): return f"{human(col[:-5]).capitalize()} type."
    if col.endswith("_json"): return f"{human(col[:-5]).capitalize()} as JSON."
    return f"{human(col).capitalize()}."
