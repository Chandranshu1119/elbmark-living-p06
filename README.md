# Elbmark Living (P06)

Commerce and go-to-market analytics portfolio project. A fictional DACH home, outdoor and fitness retailer.

- **Demo shop** (`docs/`): static HTML/CSS/JS, 180 products, cart, checkout, B2B quote form. Built to produce GA4/GTM data: e-commerce events through `dataLayer`, Consent Mode v2, a cookie banner. Nothing is charged and nothing ships.
- **Data side**: raw layer on BigQuery (`p06_raw`, 56 tables, about 3M rows) modelled with dbt (`dbt/`): staging, intermediate, 34 contracted marts and a dbt Semantic Layer with 207 metrics, dev/ci/prod environments and a metadata-driven pipeline. Looker Studio dashboards and n8n automations are in progress.
  - [Data lineage and audit](dbt/docs/lineage.html): every table and column from raw to metric.
  - [Semantic model guide](dbt/docs/semantic_model.html): business rules, P&L ladder, metric catalog.
  - [dbt project README](dbt/README.md): environments, pipeline, conventions.

Live shop: https://chandranshu1119.github.io/elbmark-living-p06/

Product photos are from Unsplash (see `docs/assets/img/products/CREDITS.md`); other products use generated studio-style illustrations. This is a demo: no real orders, no real brands.

## Data

All data is synthetic (no real personal data).

- **Samples** (in this repo): `data/samples/` holds the first 100 rows of each of the 56 `p06_raw` tables as CSV, to browse the schema.
- **Full data** (GitHub Release): [`data-v1`](https://github.com/Chandranshu1119/elbmark-living-p06/releases/tag/data-v1) has `p06_raw_full.zip` (about 34 MB, 56 gzipped CSVs).

```bash
gh release download data-v1 --repo Chandranshu1119/elbmark-living-p06 --pattern 'p06_raw_full.zip'
unzip p06_raw_full.zip -d data/full   # data/full/ and *.zip are gitignored
```

Regenerate with `scripts/export_data.sh samples|full` (needs `bq`, BigQuery access to `p06_raw`).
