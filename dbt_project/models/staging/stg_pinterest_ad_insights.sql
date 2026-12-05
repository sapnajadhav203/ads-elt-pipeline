{{ config(
    partition_by={'field': 'report_date', 'data_type': 'date'},
    cluster_by=['campaign_id']
) }}

with source as (

    select * from {{ source('raw_ads', 'raw_pinterest_ad_insights') }}

),

deduped as (

    select
        *,
        row_number() over (
            partition by ad_account_id, ad_id, `date`
            order by _ingested_at desc
        ) as _rn
    from source

)

select
    'pinterest'                                              as platform,
    cast(ad_account_id as string)                            as account_id,
    cast(campaign_id as string)                              as campaign_id,
    campaign_name,
    cast(ad_group_id as string)                              as ad_group_id,
    cast(ad_id as string)                                    as ad_id,
    cast(`date` as date)                                     as report_date,
    upper(currency)                                          as currency,
    cast(spend_in_micro_dollar as numeric) / 1000000         as spend,       -- micro-dollars -> dollars
    cast(total_impression as int64)                          as impressions,
    cast(total_clickthrough as int64)                        as clicks,
    cast(total_conversions as numeric)                       as conversions,
    _batch_id,
    _ingested_at
from deduped
where _rn = 1
