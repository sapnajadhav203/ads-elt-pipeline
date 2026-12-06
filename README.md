# Multi-Platform Ads ELT Pipeline

Python → BigQuery (raw) → dbt (staging → analytics), orchestrated with GitHub Actions.

Pulls daily ad performance from **Google Ads, TikTok and Pinterest**, lands it untouched in BigQuery,
then harmonises three different API shapes into one cross-platform model with tests, docs and lineage.

> Every connector has a deterministic **synthetic mode** that emits each platform's *native* raw shape
> (different names, units and types). The repo runs end to end with zero ad accounts, and you can switch
> any platform to its real API just by adding credentials.

## Architecture

```mermaid
flowchart LR
    subgraph Sources
      G[Google Ads API]
      T[TikTok Marketing API]
      P[Pinterest API v5]
      S[(Synthetic generator)]
    end
    G & T & P -.fallback.-> S
    G & T & P --> E[Python extractors<br/>retry + pagination]
    S --> E
    E -->|load jobs<br/>partition overwrite| R[(BigQuery<br/>raw_ads)]
    R --> ST[(staging<br/>stg_* tables)]
    ST --> I[int_ad_performance_unioned]
    I --> F[(analytics<br/>fct_ad_performance_daily)]
    F --> M1[mart_platform_comparison_weekly]
    F --> M2[mart_campaign_leaderboard_30d]
    I --> D1[dim_campaign]
    F --> BI[Looker Studio]
    GH[GitHub Actions<br/>daily cron] -. orchestrates .-> E
    GH -. dbt build + test .-> ST
```

| Layer | Dataset | Objects | Purpose |
|---|---|---|---|
| Raw | `raw_ads` | `raw_google_ads_ad_insights`, `raw_tiktok_ad_insights`, `raw_pinterest_ad_insights` | As received from each API, plus `_report_date`, `_source`, `_batch_id`, `_ingested_at`. Partitioned by day. |
| Staging | `staging` | `stg_*` (tables), `int_ad_performance_unioned` (view) | Rename, cast, convert units (micros → currency), dedupe to latest batch, one common schema. |
| Analytics | `analytics` | `fct_ad_performance_daily`, `dim_campaign`, `dim_date`, `mart_platform_comparison_weekly`, `mart_campaign_leaderboard_30d` | Incremental fact (ad x day) + dims + dashboard-ready marts. |

## Design decisions (talking points)

- **Idempotent loads.** Each run writes to a partition decorator (`table$YYYYMMDD`) with `WRITE_TRUNCATE`, so a re-run replaces that day instead of duplicating it. Backfills are the same command with a date range.
- **Load jobs, not streaming inserts.** Free in the BigQuery sandbox/free tier and the cheaper pattern for batch data.
- **Late-arriving conversions.** The daily job reloads the last 3 days; the incremental fact re-processes a rolling `lookback_days` (default 7) window via `MERGE` on a surrogate key.
- **Raw stays raw.** TikTok metrics stay strings and Google cost stays in micros in `raw_ads`. All casting and unit conversion happens in dbt, where it is tested and versioned.
- **Defensive dedupe.** Staging keeps only the newest `_ingested_at` row per natural key.
- **Schema drift.** Raw loads use `ALLOW_FIELD_ADDITION`; the fact uses `on_schema_change: append_new_columns`.
- **Environment isolation.** `generate_schema_name` writes to `staging`/`analytics` in prod, and `<DBT_DEV_SCHEMA>_staging/_analytics` elsewhere. PR CI builds into `ci_pr_<n>_*` and drops them afterwards.
- **Quality gates.** Not-null, uniqueness on grain, accepted values, `spend >= 0`, `clicks <= impressions`, no future dates, and source freshness (warn 36h / error 72h).
- **Currency.** Synthetic data is all USD. A `warn`-level test flags non-USD rows; real multi-currency accounts need an FX model before aggregating spend across platforms.

## Quick start

### 1. Prerequisites
Python 3.11+, a GCP project (the free BigQuery sandbox works), `gcloud` CLI.

### 2. Configure
```bash
git clone <your-repo> && cd ads-elt-pipeline
python -m venv .venv && source .venv/bin/activate
make install
cp .env.example .env            # set GCP_PROJECT_ID
gcloud auth application-default login
# optional: create service account + datasets
PROJECT_ID=<your-project> ./scripts/setup_gcp.sh
```

### 3. Run locally
```bash
set -a; source .env; set +a
make ingest        # last 3 days, all sources (synthetic unless credentials are set)
make dbt-build     # deps + run + test
make dbt-docs      # lineage graph at localhost:8080
```

Backfill example:
```bash
python -m ingestion.run --source all --start 2026-10-01 --end 2026-11-29
```

### 4. Enable GitHub Actions
Repo → Settings → Secrets and variables → Actions:

| Secret | Required | Notes |
|---|---|---|
| `GCP_PROJECT_ID` | yes | |
| `GCP_SA_KEY` | yes | JSON key of the service account (BigQuery Data Editor + Job User) |
| `TIKTOK_ACCESS_TOKEN`, `TIKTOK_ADVERTISER_ID` | no | enables the real TikTok connector |
| `PINTEREST_ACCESS_TOKEN`, `PINTEREST_AD_ACCOUNT_ID` | no | enables the real Pinterest connector |
| `GOOGLE_ADS_DEVELOPER_TOKEN`, `_CLIENT_ID`, `_CLIENT_SECRET`, `_REFRESH_TOKEN`, `_CUSTOMER_ID`, `_LOGIN_CUSTOMER_ID` | no | enables the real Google Ads connector |

Optional repo variable: `BQ_LOCATION` (default `US`).

| Workflow | Trigger | What it does |
|---|---|---|
| `pipeline.yml` | daily 03:00 UTC + manual | ingest → `dbt source freshness` → `dbt build` → docs artifacts. Manual inputs: source, mode, backfill range, full refresh. |
| `ci.yml` | PRs / push to main | ruff + pytest, `dbt parse`, then a `dbt build` into a temporary `ci_pr_<n>` dataset that is dropped afterwards. |
| `docs.yml` | after a successful pipeline | publishes the dbt docs site (lineage graph) to GitHub Pages. Enable Pages with source "GitHub Actions". |

## Real API notes

Each platform's API changes between versions, so verify field names against current docs.

- **TikTok:** `/open_api/v1.3/report/integrated/get/`, `AUCTION_AD` level. A sandbox advertiser returns limited data.
- **Pinterest:** v5 `ads/analytics` (max 100 ad ids per call). Needs a business account and an app; access may require approval.
- **Google Ads:** GAQL over `ad_group_ad`. Needs a developer token and OAuth; a test account returns dummy data. Install `requirements-real.txt`.
- Switch behaviour with `--mode auto|api|synthetic` (auto = API when credentials are present).

## Example analytics queries

```sql
-- Weekly efficiency by platform
SELECT week_start, platform, spend, ctr, cpa, spend_wow_change
FROM analytics.mart_platform_comparison_weekly
WHERE is_complete_week
ORDER BY week_start DESC, spend DESC;

-- Best campaigns by CPA in the last 30 days
SELECT * FROM analytics.mart_campaign_leaderboard_30d
ORDER BY cpa_rank_in_platform, platform;
```

Connect Looker Studio to `analytics.fct_ad_performance_daily` and the two marts for a dashboard.

## Repo layout

```
ingestion/            extractors, synthetic generator, BigQuery loader, CLI (run.py)
dbt_project/          models (staging / intermediate / analytics), tests, macros, profiles
scripts/              GCP bootstrap, CI dataset cleanup
tests/                pytest unit tests (synthetic data, extractors, loader, utils)
.github/workflows/    pipeline.yml, ci.yml, docs.yml
```

## Ideas to extend

Add Meta/Snap/LinkedIn connectors (subclass `BaseExtractor`), an FX-rates seed and currency conversion model,
dbt snapshots for campaign attributes (SCD2), Elementary or Great Expectations for anomaly detection,
and Terraform for the GCP setup.

