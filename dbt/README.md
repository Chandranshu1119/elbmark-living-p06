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
