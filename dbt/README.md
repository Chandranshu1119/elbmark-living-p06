# dbt project: Elbmark Living (P06)

Staging layer on BigQuery (`p06_raw` -> `p06_staging`, EU). Marts follow.

```bash
pip install dbt-bigquery
gcloud auth application-default login
cp profiles.yml.example ~/.dbt/profiles.yml   # merge into your existing file if you have one
cd dbt && dbt build
```

- `pass_through` macro: thin view with explicit columns read from the source (no `SELECT *`).
- `stg_sessions`, `stg_web_events_synthetic`, `stg_orders_confirmed_events`: standardised models with tests.
- Schemas resolve to `p06_staging` / `p06_marts` via `generate_schema_name`.

## Marts
`fct_orders`, `dim_customers`, `fct_sessions_daily` in `p06_marts` (tables).

Note: if `dbt` on your PATH is a different binary (e.g. dbt Fusion in `~/.local/bin`), call the pip-installed one explicitly (`python -m pip show dbt-core` / `which -a dbt`).
