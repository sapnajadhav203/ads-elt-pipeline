{{ config(
    partition_by={'field': 'report_date', 'data_type': 'date'},
    cluster_by=['campaign_id']
) }}

with source as (

    select * from {{ source('raw_ads', 'raw_tiktok_ad_insights') }}

),

deduped as (

    select
        *,
        row_number() over (
            partition by advertiser_id, ad_id, stat_time_day
            order by _ingested_at desc
        ) as _rn
    from source

)

select
    'tiktok'                                                        as platform,
    cast(advertiser_id as string)                                   as account_id,
    cast(campaign_id as string)                                     as campaign_id,
    campaign_name,
    cast(adgroup_id as string)                                      as ad_group_id,
    cast(ad_id as string)                                           as ad_id,
    safe.parse_date('%Y-%m-%d', substr(stat_time_day, 1, 10))       as report_date,
    upper(currency)                                                 as currency,
    safe_cast(spend as numeric)                                     as spend,           -- already in currency units
    safe_cast(impressions as int64)                                 as impressions,
    safe_cast(clicks as int64)                                      as clicks,
    safe_cast(conversion as numeric)                                as conversions,
    _batch_id,
    _ingested_at
from deduped
where _rn = 1
