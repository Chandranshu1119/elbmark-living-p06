"""Adds a description and data_type (for the enforced model contract) to every mart column in
models/marts/_marts.yml, keeping existing tests and descriptions.

Run from dbt/ after `dbt build` (reads column lists from BigQuery INFORMATION_SCHEMA):
    python scripts/gen_mart_docs.py
Explicit business definitions come first; naming-convention rules cover the rest.
"""
import csv, io, re, subprocess, yaml

PROJECT = "project-f7c3b2b3-28fe-443e-b14"
YML = "models/marts/_marts.yml"

EXPLICIT = {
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
    "is_return_matured": "True when 90 days have passed since the experiment window (return-adjusted outcome is final).",
    "is_stockout": "True when closing stock is zero.",
    "is_below_reorder_point": "True when closing stock is below the reorder point of 50 units.",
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
    "avg_daily_shipped_units": "Average units shipped per day over the trailing 28 days.",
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
    EXPLICIT[f"{m}_orders"] = f"Paid orders attributed to the campaign ({mm}); fractional for linear."
    EXPLICIT[f"{m}_booked_merchandise_eur"] = f"Booked net merchandise at paid checkout attributed ({mm}, EUR)."
    EXPLICIT[f"{m}_net_revenue_eur"] = f"Realised ledger net revenue attributed ({mm}, EUR)."
    EXPLICIT[f"{m}_contribution_eur"] = f"Realised contribution before marketing attributed ({mm}, EUR)."

ENTITY = {"b2b": "B2B ", "order_item": "order item", "return_item": "returned order item", "cart": "cart"}


def human(s): return s.replace("_", " ")


def describe(col, dtype):
    if col in EXPLICIT: return EXPLICIT[col]
    if col.endswith("_key"): return f"Surrogate key: {human(col[:-4])}."
    if col.endswith("_id"): return f"Identifier of the {human(col[:-3])}."
    if col.endswith("_at_local"): return f"Berlin local time of {human(col[:-9])} (DATETIME)."
    if col.endswith("_at"): return f"Timestamp of {human(col[:-3])} (true UTC)."
    if col.endswith("_eur"):
        base = col[:-4]
        if col.startswith("lifetime_"): return f"Lifetime {human(base[9:])} over demand orders (EUR)."
        if col.startswith(("actual_", "plan_")): return f"{human(base).capitalize()} for the category-month (EUR)."
        return f"{human(base).capitalize()} (EUR)."
    if col.startswith(("is_", "has_", "was_", "reached_", "had_")): return f"Flag: {human(col)}."
    if col.endswith(("_on", "_date")) or dtype == "DATE":
        base = re.sub(r"_(on|date)$", "", col)
        return f"Date: {human(base)} (Berlin)."
    if col.startswith("days_") or col.endswith("_days"): return f"{human(col).capitalize()} (days)."
    if col.endswith(("_units", "_quantity")) or col in ("units", "quantity"): return f"{human(col).capitalize()} (units)."
    if col.endswith("_rate"): return f"{human(col).capitalize()} (0-1)."
    if col.endswith("_bps"): return f"{human(col[:-4]).capitalize()} in basis points (100 bps = 1%)."
    if dtype in ("INT64", "FLOAT64", "NUMERIC"): return f"{human(col).capitalize()} (count/number)."
    return f"{human(col).capitalize()}."


out = subprocess.run(
    ["bq", f"--project_id={PROJECT}", "--location=EU", "query", "--nouse_legacy_sql", "--format=csv", "--max_rows=5000"],
    input=f"select table_name, column_name, data_type from `{PROJECT}.p06_marts.INFORMATION_SCHEMA.COLUMNS` order by table_name, ordinal_position",
    capture_output=True, text=True).stdout
rows = [r for r in csv.DictReader(io.StringIO("\n".join(l for l in out.splitlines() if "bqjob" not in l))) if r.get("data_type")]
cols_by_table = {}
for r in rows: cols_by_table.setdefault(r["table_name"], []).append((r["column_name"], r["data_type"]))

doc = yaml.safe_load(open(YML))
added = described = 0
for model in doc["models"]:
    cols = cols_by_table.get(model["name"])
    if not cols: continue
    existing = {c["name"]: c for c in model.get("columns", [])}
    new_cols = []
    for name, dtype in cols:
        c = existing.pop(name, {"name": name})
        # enforced model contract; money is exact to the cent: NUMERIC(31,2) is BigQuery's widest 2-decimal NUMERIC
        c["data_type"] = "numeric(31,2)" if dtype.startswith("NUMERIC") and name.endswith("_eur") else dtype.lower()
        if not c.get("description"):
            c["description"] = describe(name, dtype); described += 1
        if name not in [x["name"] for x in model.get("columns", [])]: added += 1
        new_cols.append(c)
    stale = list(existing)  # documented columns that no longer exist in the table are dropped
    if stale: print(f"{model['name']}: removed stale columns {stale}")
    model["columns"] = new_cols


class D(yaml.SafeDumper): pass


D.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s))
hdr = "# Column descriptions are maintained by scripts/gen_mart_docs.py (explicit definitions + naming rules).\n"
open(YML, "w").write(hdr + yaml.dump(doc, Dumper=D, sort_keys=False, width=200))
print(f"{len(doc['models'])} models, {sum(len(v) for v in cols_by_table.values())} columns, {described} descriptions written, {added} columns added")
