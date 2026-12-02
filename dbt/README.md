# dbt project: Elbmark Living (P06)

Staging layer on BigQuery (`p06_raw` -> `p06_staging`, EU). Marts follow.

```bash
pip install dbt-bigquery
gcloud auth application-default login
cp profiles.yml.example ~/.dbt/profiles.yml   # merge into your existing file if you have one
cd dbt && dbt build
```

### Metadata-driven staging

`models/staging/_sources.yml` is the single source of truth. Each raw table has `config.meta.staging`
(primary key, foreign keys, accepted values, non-negative columns, renames, booleans, JSON columns, sentinels).
From it, `scripts/gen_staging.py` generates every 1:1 `stg_<table>.sql` and `_staging.yml` (all tests), and the
`stg` macro reads its options at compile time. Generated files are never edited by hand; CI
(`.github/workflows/dbt-metadata.yml`) fails if they drift.

```bash
python scripts/gen_staging.py add <new_raw_table>   # profile it in BigQuery, append metadata, generate model + tests
python scripts/gen_staging.py generate              # after editing _sources.yml
python scripts/gen_staging.py check                 # CI: generated files match metadata
```

Hand-written exceptions: `stg_sessions` (`custom_model: true`, adds duration and flags) and the derived models in
`_staging_derived.yml`.

- `stg` macro (`macros/stg.sql`): one 1:1 view per raw table, explicit columns read from the source at compile time (no `SELECT *`).
  Options: `renames`, `booleans` (0/1 to BOOL), `json_columns` (to JSON), `null_if` (text sentinels such as 'None' to NULL).
  - **Timestamps:** raw values are Berlin wall-clock time stored as UTC. Each TIMESTAMP column `x_at` becomes
    `x_at` (true UTC instant), `x_at_local` (DATETIME, Berlin wall-clock) and `x_date` (DATE, Berlin). Timezone: `var('local_timezone')`.
  - **Money** stays as exact integer cents (`*_cents`); convert to EUR in marts.
  - **Renames:** `scenario_rules`, `source_systems`, `warehouses` were loaded without headers (`string_field_N`); staging gives them real names.
- Derived: `stg_web_events_synthetic` (shared web-event schema), `stg_orders_confirmed_events`.
- Tests (`models/staging/_staging.yml`, `tests/staging/`): unique + not_null on every primary key, relationships on every foreign key,
  accepted_values on status/type columns, non-negative amounts, and business-rule reconciliations
  (order totals, payments, attribution weights, inventory roll-forward, ledger sign convention, supplier-funding reversals).
- Schemas resolve to `p06_staging` / `p06_marts` via `generate_schema_name`.

## Standards and conventions

| Area | Practice |
|---|---|
| Layers | raw (source) -> staging (1:1 views) -> intermediate (business logic, views) -> marts (tables) -> semantic layer. Only staging reads `source()`. |
| Naming | `stg_<table>`, `int_<entity>_<verb/noun>`, `fct_<process>`, `dim_<entity>`. One raw source, so staging omits the `stg_<source>__` prefix (deliberate). |
| Metadata | `_sources.yml` drives staging models and tests; generated files are checked in CI. Every generator has a `check` mode. |
| SQL style | lowercase, CTEs, `select *` only in import CTEs, explicit final column lists in marts, no hard-coded project IDs. Business thresholds are `vars` in `dbt_project.yml`. |
| Money | Exact integer cents upstream; marts use `NUMERIC(31,2)` EUR with costs positive. |
| Time | Raw is Berlin wall-clock; staging emits true UTC plus `_local` and `_date`. |
| Access | Group `analytics_engineering`; staging and intermediate are `private`, marts `public`. |
| Contracts | Every mart has an enforced contract (names + types); BI depends only on marts. |
| Docs | Every model described; every mart column described and persisted to BigQuery (`persist_docs`); keys documented upstream. PII columns tagged `meta.pii`. |
| Tests | Keys (unique/not_null) on every model, relationships on every foreign key, accepted values, non-negative, business-rule and reconciliation tests, plus dbt unit tests for the trickiest rules. |
| Versions | `requirements.txt` pins stable dbt-core/dbt-bigquery; `require-dbt-version` in `dbt_project.yml`. |
| CI | `.github/workflows/dbt-metadata.yml`: generated-file drift checks and `dbt parse`. A warehouse-backed `dbt build` in CI needs a BigQuery service account secret (not set up). |

## Intermediate (`p06_intermediate`, views)

Business logic, one grain per model. Cents with ledger signs (revenue > 0, costs < 0) unless stated.

| Folder | Model | Grain | Purpose |
|---|---|---|---|
| finance | `int_order_ledger` | order | Ledger pivoted by component |
| finance | `int_order_marketing` | order | Allocated campaign cost (reconciles to ledger MARKETING) |
| finance | `int_order_economics` | order | Status flags, booked values, contribution ladder |
| finance | `int_item_ledger_entries` | ledger entry x item | Every ledger cent at item grain with its date (order-wide rows via source allocation, marketing by net-merch weight) |
| finance | `int_order_item_economics` | order item | Product context, lifecycle quantities, contribution ladder; sums exactly to the order |
| orders | `int_order_fulfillment` | order | Shipments, delivery, late parcels |
| orders | `int_order_after_sales` | order | Return and refund |
| orders | `int_return_items` | return item | Condition, quantities, refund, supplier-funding reversal |
| orders | `int_customer_orders` | demand order | Order number, first vs repeat, days between orders, cohort |
| marketing | `int_session_funnel` | session | Funnel steps, resulting order, channel, email click |
| marketing | `int_campaign_daily` | campaign x day | Spend, clicks, sessions, attributed orders per model (never add models) |
| marketing | `int_email_messages` | message | Delivery, engagement, click orders, opt-in at send time |
| marketing | `int_experiment_outcomes` | assignment | Window outcome; return-adjusted outcome NULL until 90 days matured |
| product | `int_product_daily_price_cost` | product x day | Valid price and landed cost (half-open validity periods) |
| product | `int_inventory_daily` | product x warehouse x day | Stock value, stock-out, reorder (< 50), days of cover |
| planning | `int_plan_vs_actual` | category x month | B2C ledger actuals vs the covering planning version |
| b2b | `int_b2b_order_economics` | B2B order | Line rollups and contribution (separate from B2C) |
| b2b | `int_b2b_pipeline` | opportunity | Stage, weighted value, quotes, resulting order |
| web | `int_web_events` | event | Synthetic events, plus GA4 when enabled |

Reconciliation tests (`tests/intermediate/`): item ledger = ledger, items sum to orders, campaign spend = ledger
MARKETING, each attribution model covers every paid order once, every order has a session, plan-vs-actual covers
every ledger cent and every budget row, B2B = commercial events.

## Marts (`p06_marts`, tables, EUR)

Conventions: EUR (NUMERIC, exact), **costs and deductions are positive** and net/profit columns already subtract
them (macro `pnl_eur_columns`), additive measures only (ratios live in the semantic layer), date-partitioned facts.

| Folder | Mart | Grain |
|---|---|---|
| core | `dim_customers`, `dim_products`, `dim_campaigns`, `dim_promotions`, `dim_suppliers`, `dim_date`, `metricflow_time_spine` | customer, product, campaign, promotion, supplier, day |
| sales | `fct_orders`, `fct_order_items`, `fct_returns`, `fct_shipments`, `fct_payment_attempts`, `fct_order_status_events` | order, item, returned item, parcel, payment attempt, status change |
| marketing | `fct_sessions`, `fct_marketing_daily`, `fct_carts`, `fct_web_events` | session, campaign x day, cart, web event |
| crm | `fct_email_messages`, `fct_experiment_assignments`, `fct_consent_events` | message, assignment, consent event |
| product | `fct_inventory_daily`, `fct_product_prices`, `fct_inventory_receipts`, `fct_inventory_movements` | product x warehouse x day, product x day, receipt, movement |
| planning | `fct_plan_vs_actual` | category x month |
| b2b | `dim_b2b_accounts`, `fct_b2b_orders`, `fct_b2b_pipeline`, `fct_b2b_quote_lines`, `fct_b2b_activities` | account, order, opportunity, quote line, activity |

Every mart column has a description (`scripts/gen_mart_docs.py`: explicit business definitions + naming rules).

Tests (`tests/marts/`): P&L ladder identities on every order and item, fct_orders = full ledger to the cent,
items = orders, dim_customers = fct_orders, one first order per buyer, campaign spend = order marketing,
parcel fulfillment = order fulfillment, successful attempts = payments, converted carts = orders, last lifecycle
status = order status.

## Semantic layer (`models/semantic/`)

28 semantic models, 141 measures, 74 business metrics (+ one base metric per measure), validated against BigQuery
with MetricFlow (`mf validate-configs`: 0 errors). YAML is generated by `scripts/gen_semantic.py`: edit that, then run it.

**Read the guide: [`docs/semantic_model.html`](docs/semantic_model.html)**: business rules, P&L ladder, entity map,
metric catalog with definitions, and example results.

```bash
pip install dbt-metricflow            # separate virtualenv recommended (it pins dbt-core 1.12)
dbt parse && mf query --metrics net_revenue,contribution_margin_after_marketing_pct --group-by metric_time__year
scripts/refresh_semantic_examples.sh && python scripts/gen_semantic_html.py   # rebuild the guide
```

## GA4 (disabled until linked)

`stg_ga4_events` maps the GA4 BigQuery export to the shared web-event schema. Link the property (G-M9T0BLXBNY) in
GA4 Admin > Product links > BigQuery links, then build with `--vars '{ga4_dataset: analytics_<property_id>}'`.

Note: if `dbt` on your PATH is a different binary (e.g. dbt Fusion in `~/.local/bin`), call the pip-installed one explicitly (`python -m pip show dbt-core` / `which -a dbt`).
