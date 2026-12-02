#!/usr/bin/env bash
# Export p06_raw from BigQuery: small samples for the repo, full gzipped CSVs for a GitHub Release.
# Needs: bq (gcloud auth login), optionally gh (gh auth login) to publish.
# Usage: scripts/export_data.sh samples | full | release
set -euo pipefail
PROJECT="project-f7c3b2b3-28fe-443e-b14"
DATASET="p06_raw"
cd "$(dirname "$0")/.."

tables() {
  bq --project_id="$PROJECT" --location=EU query --nouse_legacy_sql --format=csv --max_rows=1000 \
    "SELECT table_name FROM \`$PROJECT.$DATASET\`.INFORMATION_SCHEMA.TABLES ORDER BY table_name" | tail -n +2
}

case "${1:-}" in
  samples)
    mkdir -p data/samples
    for t in $(tables); do
      bq --project_id="$PROJECT" --location=EU query --nouse_legacy_sql --format=csv --max_rows=100 \
        "SELECT * FROM \`$PROJECT.$DATASET.$t\` ORDER BY 1 LIMIT 100" > "data/samples/$t.csv"
      echo "sample: $t"
    done ;;
  full)
    mkdir -p data/full
    for t in $(tables); do
      bq --project_id="$PROJECT" --location=EU query --nouse_legacy_sql --format=csv --max_rows=100000000 \
        "SELECT * FROM \`$PROJECT.$DATASET.$t\`" | gzip -9 > "data/full/$t.csv.gz"
      echo "full: $t"
    done
    (cd data/full && zip -q ../p06_raw_full.zip ./*.csv.gz) ;;
  release)
    gh release create data-v1 data/p06_raw_full.zip --title "P06 raw data (synthetic), v1" \
      --notes "Synthetic data for Elbmark Living (P06): 56 tables as gzipped CSV. No real personal data." ;;
  *) echo "usage: $0 samples|full|release" >&2; exit 1 ;;
esac
