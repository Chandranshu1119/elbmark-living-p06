#!/usr/bin/env bash
# One-time setup: lets GitHub Actions run dbt against BigQuery WITHOUT a key file (Workload Identity Federation).
# GitHub's short-lived OIDC token is exchanged for Google credentials; only this repository is accepted.
#
# Creates in the GCP project:
#   - service account dbt-github           roles: BigQuery Data Editor + BigQuery Job User (project)
#   - workload identity pool "github" with OIDC provider "elbmark-repo" (condition: repository == this repo)
#   - binding: this repo may impersonate the service account
# Sets in the GitHub repo (repository variables, not secrets: these values are not sensitive):
#   GCP_WIF_PROVIDER, GCP_SA_EMAIL
#
# Needs: gcloud (project owner), gh (repo admin). Safe to re-run. Undo: see the bottom of this file.
set -euo pipefail
P=project-f7c3b2b3-28fe-443e-b14
REPO=Chandranshu1119/elbmark-living-p06
SA_NAME=dbt-github
SA="$SA_NAME@$P.iam.gserviceaccount.com"
PN=$(gcloud projects describe "$P" --format='value(projectNumber)')

gcloud services enable iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com --project "$P"

gcloud iam service-accounts describe "$SA" --project "$P" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "$SA_NAME" --project "$P" \
    --display-name "dbt CI/CD (GitHub Actions, keyless)" --description "dbt CI and prod deploys from $REPO"
for role in roles/bigquery.dataEditor roles/bigquery.jobUser; do
  gcloud projects add-iam-policy-binding "$P" --member "serviceAccount:$SA" --role "$role" --condition=None --quiet >/dev/null
done

gcloud iam workload-identity-pools describe github --project "$P" --location global >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools create github --project "$P" --location global --display-name "GitHub Actions"
gcloud iam workload-identity-pools providers describe elbmark-repo --project "$P" --location global \
    --workload-identity-pool github >/dev/null 2>&1 || \
  gcloud iam workload-identity-pools providers create-oidc elbmark-repo --project "$P" --location global \
    --workload-identity-pool github --display-name "elbmark-living-p06 repo" \
    --issuer-uri "https://token.actions.githubusercontent.com" \
    --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition "assertion.repository == '$REPO'"

gcloud iam service-accounts add-iam-policy-binding "$SA" --project "$P" --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/projects/$PN/locations/global/workloadIdentityPools/github/attribute.repository/$REPO" \
  --quiet >/dev/null

PROVIDER="projects/$PN/locations/global/workloadIdentityPools/github/providers/elbmark-repo"
gh variable set GCP_WIF_PROVIDER --repo "$REPO" --body "$PROVIDER"
gh variable set GCP_SA_EMAIL --repo "$REPO" --body "$SA"
echo "Done. GitHub Actions can now run dbt CI and deploys as $SA (no key file)."

# Undo:
#   gh variable delete GCP_WIF_PROVIDER --repo $REPO; gh variable delete GCP_SA_EMAIL --repo $REPO
#   gcloud iam workload-identity-pools delete github --project $P --location global
#   gcloud projects remove-iam-policy-binding $P --member serviceAccount:$SA --role roles/bigquery.dataEditor
#   gcloud projects remove-iam-policy-binding $P --member serviceAccount:$SA --role roles/bigquery.jobUser
#   gcloud iam service-accounts delete $SA --project $P
