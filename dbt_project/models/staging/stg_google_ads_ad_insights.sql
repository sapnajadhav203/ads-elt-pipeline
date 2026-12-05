{{ config(
    partition_by={'field': 'report_date', 'data_type': 'date'},
    cluster_by=['campaign_id']
) }}

with source as (

    select * from {{ source('raw_ads', 'raw_google_ads_ad_insights') }}

),

deduped as (

    select
        *,
        row_number() over (
            partition by customer_id, ad_id, segments_date
            order by _ingested_at desc
        ) as _rn
    from source

)

select
    'google_ads'                                        as platform,
    cast(customer_id as string)                         as account_id,
    cast(campaign_id as string)                         as campaign_id,
    campaign_name,
    cast(ad_group_id as string)                         as ad_group_id,
    cast(ad_id as string)                               as ad_id,
    cast(segments_date as date)                         as report_date,
    upper(customer_currency_code)                       as currency,
    cast(metrics_cost_micros as numeric) / 1000000      as spend,            -- micros -> currency units
    cast(metrics_impressions as int64)                  as impressions,
    cast(metrics_clicks as int64)                       as clicks,
    cast(metrics_conversions as numeric)                as conversions,
    _batch_id,
    _ingested_at
from deduped
where _rn = 1
