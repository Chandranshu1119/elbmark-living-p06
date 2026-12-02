# dbt project: Elbmark Living (P06)

Staging layer on BigQuery (`p06_raw` -> `p06_staging`, EU). Marts follow.

```bash
pip install dbt-bigquery
gcloud auth application-default login
cp profiles.yml.example ~/.dbt/profiles.yml   # merge into your existing file if you have one
cd dbt && dbt build
```

- `stg` macro (`macros/stg.sql`): one 1:1 view per raw table, explicit columns read from the source at compile time (no `SELECT *`).
  - **Timestamps:** raw values are Berlin wall-clock time stored as UTC. Each TIMESTAMP column `x_at` becomes
    `x_at` (true UTC instant), `x_at_local` (DATETIME, Berlin wall-clock) and `x_date` (DATE, Berlin). Timezone: `var('local_timezone')`.
  - **Money** stays as exact integer cents (`*_cents`); convert to EUR in marts.
  - **Renames:** `scenario_rules`, `source_systems`, `warehouses` were loaded without headers (`string_field_N`); staging gives them real names.
- Derived: `stg_web_events_synthetic` (shared web-event schema), `stg_orders_confirmed_events`.
- Tests (`models/staging/_staging.yml`, `tests/staging/`): unique + not_null on every primary key, relationships on every foreign key,
  accepted_values on status/type columns, non-negative amounts, and business-rule reconciliations
  (order totals, payments, attribution weights, inventory roll-forward, ledger sign convention, supplier-funding reversals).
- Schemas resolve to `p06_staging` / `p06_marts` via `generate_schema_name`.

## Intermediate (`p06_intermediate`, views)

- `int_order_ledger`: commerce ledger pivoted to order grain by component (cents, ledger signs: revenue > 0, costs < 0).
- `int_order_marketing`: campaign cost allocated per paid order (negated to ledger sign); reconciles to ledger MARKETING.
- `int_order_fulfillment`, `int_order_after_sales`: shipments, returns and refunds at order grain.
- `int_order_economics`: one row per order with status flags, booked values and the contribution ladder:
  `net_revenue` -> `gross_profit` (+ product COGS, COGS recovery, supplier funding) -> `contribution_before_marketing`
  (+ fulfillment, payment fees, return processing) -> `contribution_after_marketing` (+ allocated marketing).
  Revenue is ledger-based (recognized on delivery, net of return credits); pending and cancelled orders carry no revenue.

## Marts (`p06_marts`, tables, EUR)

- `fct_orders`: one row per order, all statuses; `is_demand_order` = paid and not cancelled.
- `dim_customers`: lifetime stats over demand orders, latest email consent.
- `fct_sessions_daily`: sessions per Berlin date and device.
- Reconciliation tests (`tests/marts/`): order economics = full ledger total, mart net revenue = ledger revenue components,
  one mart row per staged order, contribution ladder adds up, no revenue on unpaid/cancelled orders, dim_customers = fct_orders.

## GA4 (disabled until linked)

`stg_ga4_events` maps the GA4 BigQuery export to the shared web-event schema. Link the property (G-M9T0BLXBNY) in
GA4 Admin > Product links > BigQuery links, then build with `--vars '{ga4_dataset: analytics_<property_id>}'`.

Note: if `dbt` on your PATH is a different binary (e.g. dbt Fusion in `~/.local/bin`), call the pip-installed one explicitly (`python -m pip show dbt-core` / `which -a dbt`).
