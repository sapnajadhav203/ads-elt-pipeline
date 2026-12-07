{{ config(
    materialized='table',
    partition_by={'field': 'report_date', 'data_type': 'date'},
    cluster_by=['platform', 'campaign_id']
) }}

{#- Grain: one row per platform x ad x day.
    Rebuilt in full on every run. The BigQuery sandbox does not allow DML (MERGE), so an incremental
    model is not possible here; at this data volume a full rebuild is cheap. -#}

select
    {{ dbt_utils.generate_surrogate_key(['platform', 'account_id', 'ad_id', 'report_date']) }}
                                                    as ad_performance_key,
    platform,
    account_id,
    campaign_id,
    campaign_name,
    ad_group_id,
    ad_id,
    report_date,
    currency,
    spend,
    impressions,
    clicks,
    conversions,
    safe_divide(clicks, impressions)                as ctr,
    safe_divide(spend, clicks)                      as cpc,
    safe_divide(spend, impressions) * 1000          as cpm,
    safe_divide(spend, conversions)                 as cpa,
    safe_divide(conversions, clicks)                as conversion_rate,
    _ingested_at
from {{ ref('int_ad_performance_unioned') }}
