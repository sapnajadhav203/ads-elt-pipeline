{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='ad_performance_key',
    partition_by={'field': 'report_date', 'data_type': 'date'},
    cluster_by=['platform', 'campaign_id'],
    on_schema_change='append_new_columns'
) }}

{#- Grain: one row per platform x ad x day.
    Incremental runs re-process the last `lookback_days` to absorb late conversions. -#}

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

{% if is_incremental() %}
where report_date >= date_sub(current_date(), interval {{ var('lookback_days') }} day)
{% endif %}
