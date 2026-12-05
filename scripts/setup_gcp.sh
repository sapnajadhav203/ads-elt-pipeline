#!/usr/bin/env bash
# One-time GCP bootstrap. Requires the gcloud + bq CLIs and `gcloud auth login`.
#   PROJECT_ID=my-project ./scripts/setup_gcp.sh
set -euo pipefail

: "${PROJECT_ID:?Set PROJECT_ID}"
LOCATION="${BQ_LOCATION:-US}"
SA_NAME="ads-elt-runner"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud config set project "$PROJECT_ID"
gcloud services enable bigquery.googleapis.com

# Service account used by GitHub Actions
gcloud iam service-accounts create "$SA_NAME" --display-name="Ads ELT runner" || true
for role in roles/bigquery.dataEditor roles/bigquery.jobUser roles/bigquery.readSessionUser; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member="serviceAccount:${SA_EMAIL}" --role="$role" --condition=None >/dev/null
done

# Datasets (dbt would create staging/analytics itself; raw is created by ingestion too)
for ds in raw_ads staging analytics; do
  bq --location="$LOCATION" mk --dataset --if_exists=skip "${PROJECT_ID}:${ds}" 2>/dev/null \
    || bq --location="$LOCATION" mk --dataset "${PROJECT_ID}:${ds}" || true
done

# Key for the GCP_SA_KEY GitHub secret. Delete the local file after pasting it into GitHub.
gcloud iam service-accounts keys create sa-key.json --iam-account="$SA_EMAIL"
echo
echo "Done. Add these GitHub repo secrets:"
echo "  GCP_PROJECT_ID = ${PROJECT_ID}"
echo "  GCP_SA_KEY     = (contents of sa-key.json)  <- then delete the file"
