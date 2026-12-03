# dbt project: Elbmark Living (P06)

BigQuery (EU): `p06_raw` -> staging -> intermediate -> marts -> semantic layer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt                  # pinned stable dbt-core / dbt-bigquery
gcloud auth application-default login
cp profiles.yml.example ~/.dbt/profiles.yml      # merge into your existing file if you have one
export DBT_USER=<your_handle>                     # your dev datasets: dbt_<handle>_*
python scripts/pipeline.py run build             # full build + tests into your dev datasets
```

## Environments

| Environment | dbt target | Datasets | Who builds it | When |
|---|---|---|---|---|
| **dev** | `dev` (default) | `dbt_<user>_staging`, `_intermediate`, `_marts` | each developer | any time, from a laptop |
| **ci** | `ci` | `dbt_ci_pr_<n>_*`, dropped after the run | GitHub Actions (`dbt-ci.yml`) | every pull request touching `dbt/` |
| **prod** | `prod` | `p06_staging`, `p06_intermediate`, `p06_marts` | GitHub Actions (`dbt-deploy.yml`) | merge to `main` or on demand (no timer: raw is a static extract) |

- All environments read the same source `p06_raw` and live in one GCP project, separated by dataset. Dataset names use
  dbt's default `<target dataset>_<layer>` rule, so there is no custom `generate_schema_name`.
- BI tools and analysts read **prod marts only** (`p06_marts`).
- **Guard rails** (`macros/environments.sql`, run as `on-run-start`): a non-prod target must write to a `dbt_*` dataset;
  the prod target must write to `p06`, and refuses to build unless `DBT_PROD_DEPLOY=true`, which only the pipeline runner
  sets (in CI, or locally with `--allow-prod`).
- Cost limits: `maximum_bytes_billed` per query (50 GB dev/ci, 200 GB prod), timeouts and one retry, set in the profiles.
- Clean up a dev sandbox: `dbt run-operation drop_environment_datasets` (add `--args '{dry_run: true}'` to preview). It refuses prod.
- **CI/CD authentication is keyless** (Workload Identity Federation): GitHub's short-lived OIDC token is exchanged for
  Google credentials of service account `dbt-github` (BigQuery Data Editor + Job User), and only this repository is
  accepted. No key file exists to leak or rotate. One-time setup by a project owner: `bash scripts/setup_ci_identity.sh`
  (from the repo root; it also sets the repo variables `GCP_WIF_PROVIDER` and `GCP_SA_EMAIL`). Until then the CI and
  deploy workflows skip with a notice.
- **No schedule on purpose.** `p06_raw` is a static synthetic extract, so prod is rebuilt on merge to `main` (or on
  demand), not on a timer. When raw data starts loading recurringly (the daily GA4 export), add `schedule:` to the
  `deploy` job in `pipeline.yml` and the same cron to `dbt-deploy.yml`; `pipeline.py check` verifies they match.

## Metadata-driven pipeline

| Metadata | Drives |
|---|---|
| `models/staging/_sources.yml` (`config.meta.staging`) | every 1:1 staging model and all its tests (`scripts/gen_staging.py`) |
| `pipeline.yml` | environments (target, datasets, auth, cost limits, protection) and jobs (steps, selectors, schedule) |
| `selectors.yml` | which nodes each job step builds (one selector per layer, each including its `tests/<layer>` folder) |
| `scripts/gen_semantic.py` config | semantic models and metrics |
| `scripts/glossary.py` | one definition per column name: business terms, money bases, verb-aware date/time rules |
| `scripts/gen_column_docs.py` | every column of intermediate, derived staging and marts: glossary, then hand-written text, then the upstream column (lineage inheritance); mart contract data types |

`scripts/pipeline.py` is the only runner. It is generic: it reads a job from `pipeline.yml` and executes its steps
against the chosen environment, stops at the first failing step, drops throwaway CI datasets, and writes
`target/pipeline_run.json` (and a GitHub job summary). Workflows contain no dbt commands of their own.

```bash
python scripts/pipeline.py list                               # environments and jobs
python scripts/pipeline.py run build                          # dev: everything, with unit tests
python scripts/pipeline.py run layer --layer marts            # dev: one layer
python scripts/pipeline.py run deploy --env prod --dry-run    # show what prod runs
python scripts/pipeline.py check                              # pipeline.yml vs selectors, vars, profiles, workflow schedules
```

| Job | Environment | Steps |
|---|---|---|
| `build` | dev | generated-file checks, `dbt build` of everything incl. unit tests, drop orphaned relations, docs, column-doc check, audit (structure + data), lineage page |
| `layer` | dev | `dbt build` of one layer |
| `ci` | ci | generated-file checks; slim CI: `state:modified+` with `--defer` to the last prod manifest (full build if none); structural audit |
| `deploy` | prod (merge to main / on demand) | generated-file checks; staging, intermediate, marts built one layer at a time (a failing layer stops the deploy before BI tables change); unit tests excluded (they ran in CI); drop orphaned relations; `docs generate --static`; column-doc check; audit (structure + data); lineage page |

Adding a job or a schedule is a `pipeline.yml` edit (a schedule also needs the same cron in `dbt-deploy.yml`, which `check` verifies).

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
| Docs | Every source table and column (with type) and every column of every model is described (100%, from `scripts/glossary.py`); mart docs persisted to BigQuery (`persist_docs`). PII columns tagged `meta.pii` from source to mart. |
| Tests | Keys (unique/not_null) on every model, relationships on every foreign key in staging and marts, accepted values, non-negative, business-rule and reconciliation tests, plus dbt unit tests for the trickiest rules. |
| Audit | `scripts/audit_project.py`: 30 rules (modeling, structure, governance, documentation, testing, data, performance), run by every pipeline job. |
| Lineage | [`docs/lineage.html`](docs/lineage.html): model- and column-level lineage raw -> exposures, plus the audit. |
| Versions | `requirements.txt` pins stable dbt-core/dbt-bigquery; `require-dbt-version` in `dbt_project.yml`. |
| Environments | dev / ci / prod separated by dataset, guarded by `on-run-start`; prod only via CI (or an explicit `--allow-prod`). |
| CI/CD | `dbt-metadata.yml` (drift checks, `pipeline.py check`, `dbt parse`), `dbt-ci.yml` (slim CI per PR), `dbt-deploy.yml` (prod on merge to main or on demand; keeps manifest, static docs, lineage and audit as artifacts). The last two authenticate keylessly (`scripts/setup_ci_identity.sh`). |
| Orchestration | Metadata-driven: `pipeline.yml` + `selectors.yml`, executed by `scripts/pipeline.py`. |

## Lineage, audit and documentation

**Open [`docs/lineage.html`](docs/lineage.html)**: an interactive map of all 202 nodes (56 raw tables, 57 staging,
24 intermediate, 34 marts, 30 semantic models, exposures). Click a table for its columns, descriptions, tests and
neighbours; click a column to trace it to the raw source (column lineage parsed from compiled SQL with sqlglot).
Deep links: `docs/lineage.html#m=fct_orders&c=net_revenue_eur`.

| Rule group | Examples (`scripts/audit_project.py`) |
|---|---|
| Modeling | every source staged; only staging reads sources; no upstream-layer refs; no dead ends; facts exposed; view chains <= 4; no hard-coded datasets |
| Structure / governance | naming by layer; materialization by layer; marts public + contracted; ownership group; PII tagged; exposures declared |
| Documentation | every model, source table, source column and model column described |
| Testing | primary key on every model; relationships on mart foreign keys; unit tests |
| Data (`--warehouse`) | raw schema drift vs declared columns; raw = staging row counts; no empty marts; no all-NULL columns; dates in range; large facts partitioned; no orphaned tables |

```bash
python scripts/gen_staging.py sync-columns     # declare raw columns (type + description) from BigQuery
python scripts/gen_column_docs.py              # document every model column (after dbt docs generate)
python scripts/audit_project.py --warehouse    # 30 rules; writes target/audit.json
python scripts/gen_lineage.py                  # docs/lineage.html
dbt run-operation drop_orphaned_relations      # preview tables/views no model produces any more
```

## Intermediate (`p06_intermediate`, views; `int_order_economics` is a table)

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
| core | `dim_customers`, `dim_products`, `dim_campaigns`, `dim_promotions`, `dim_suppliers`, `dim_date`, `metricflow_time_spine`, `dim_source_systems`, `dim_scenario_rules` | customer, product, campaign, promotion, supplier, day, source system, scenario rule |
| sales | `fct_orders`, `fct_order_items`, `fct_returns`, `fct_return_credits`, `fct_shipments`, `fct_payment_attempts`, `fct_order_status_events` | order, item, returned item, credit note, parcel, payment attempt, status change |
| marketing | `fct_sessions`, `fct_marketing_daily`, `fct_carts`, `fct_web_events` | session, campaign x day, cart, web event |
| crm | `fct_email_messages`, `fct_experiment_assignments`, `fct_consent_events` | message, assignment, consent event |
| product | `fct_inventory_daily`, `fct_product_prices`, `fct_inventory_receipts`, `fct_inventory_movements` | product x warehouse x day, product x day, receipt, movement |
| planning | `fct_plan_vs_actual` | category x month |
| b2b | `dim_b2b_accounts`, `fct_b2b_orders`, `fct_b2b_pipeline`, `fct_b2b_quote_lines`, `fct_b2b_activities`, `fct_b2b_commercial_events` | account, order, opportunity, quote line, activity, lifecycle event |

Every mart column has a description and contract type (`scripts/gen_column_docs.py`). A new mart cannot build before its
contract exists, so the generator reads its columns from a free BigQuery dry run: `dbt compile -s <model>` ->
`python scripts/gen_column_docs.py` -> `dbt build`.

Tests (`tests/marts/`): P&L ladder identities on every order and item, fct_orders = full ledger to the cent,
items = orders, dim_customers = fct_orders, one first order per buyer, campaign spend = order marketing,
parcel fulfillment = order fulfillment, successful attempts = payments, converted carts = orders, last lifecycle
status = order status, return credits = order return deductions, B2B event stream = B2B order economics.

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

## GA4 (ready, waiting for the link)

`stg_ga4_events` maps the GA4 BigQuery export of the live shop (property G-M9T0BLXBNY) to the shared web-event schema,
and `int_web_events` / `fct_web_events` union it with the synthetic events (`data_source` = `ga4` / `synthetic`).
It is validated against Google's public GA4 sample export (`bigquery-public-data.ga4_obfuscated_sample_ecommerce`):
the compiled model dry-runs cleanly and its 15 shared columns match the synthetic events in name and type. Exact
duplicate export rows are removed; foreign-key tests on `fct_web_events` session/customer/cart apply to synthetic rows
only (GA4 sessions and visitors have their own identifiers); products share the `SKU-…` catalogue IDs and stay tested.

To switch it on (needs GA4 property admin, a one-time UI step):
1. GA4 Admin > Product links > BigQuery links > Link: project `project-f7c3b2b3-28fe-443e-b14`,
   **data location EU** (must match the other datasets), frequency **Daily**. The first `analytics_<property_id>`
   dataset appears within about 24 hours.
2. Add `ga4_dataset: analytics_<property_id>` under `vars:` in `dbt_project.yml`.
3. Because raw data now arrives daily, add `schedule: "0 6 * * *"` to the `deploy` job in `pipeline.yml` and the
   same `cron` under `on: schedule:` in `.github/workflows/dbt-deploy.yml` (`pipeline.py check` verifies they match).
4. `python scripts/pipeline.py run build`, then merge to `main` to deploy.

## Scope and tooling notes

- **What is real and what is demonstration.** The models, tests, contracts, reconciliations and documentation are
  production-grade. The orchestration around them (three environments, slim CI, deploy workflow) is real and works,
  but the raw data is a static synthetic extract, so there is no recurring load yet; GA4 will be the first one.
- **Custom scripts and their standard equivalents.** Some tooling is project-specific Python instead of the usual
  packages (installing third-party dbt packages was not possible in this setup). Each maps to a standard tool:

| This project | Standard equivalent | Why kept |
|---|---|---|
| `scripts/audit_project.py` | `dbt_project_evaluator` package, plus Elementary / dbt-expectations for data checks | One report for structure and warehouse data; rules match the evaluator's |
| `scripts/gen_column_docs.py` + `glossary.py` | dbt-osmosis (documentation inheritance), `{% docs %}` blocks | Glossary + lineage inheritance in one pass; `check` mode for CI |
| `scripts/gen_lineage.py` | dbt docs / dbt Explorer column-level lineage | Column lineage without dbt Cloud; deploy also publishes the standard `dbt docs` static site |
| `scripts/pipeline.py` + `pipeline.yml` | dbt Cloud jobs, Airflow / Dagster / Prefect | Keeps job definitions as metadata in the repo; workflows stay thin |
| `scripts/gen_staging.py` | dbt-codegen (`generate_source`, `generate_base_model`) | Staging, tests and docs regenerate from `_sources.yml`, with a drift check |

Note: if `dbt` on your PATH is a different binary (e.g. dbt Fusion in `~/.local/bin`), call the pip-installed one explicitly (`python -m pip show dbt-core` / `which -a dbt`).
