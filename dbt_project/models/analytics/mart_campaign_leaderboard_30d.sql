{#- Last 30 days (relative to the newest loaded day) ranked by spend and efficiency. -#}
with bounds as (
    select max(report_date) as max_date from {{ ref('fct_ad_performance_daily') }}
),

agg as (

    select
        f.platform,
        f.campaign_id,
        any_value(f.campaign_name)              as campaign_name,
        sum(f.spend)                            as spend,
        sum(f.impressions)                      as impressions,
        sum(f.clicks)                           as clicks,
        sum(f.conversions)                      as conversions
    from {{ ref('fct_ad_performance_daily') }} f
    cross join bounds b
    where f.report_date > date_sub(b.max_date, interval 30 day)
    group by 1, 2

)

select
    platform,
    campaign_id,
    campaign_name,
    spend,
    impressions,
    clicks,
    conversions,
    safe_divide(clicks, impressions)            as ctr,
    safe_divide(spend, conversions)             as cpa,
    rank() over (order by spend desc)           as spend_rank_overall,
    rank() over (partition by platform order by safe_divide(spend, conversions)) as cpa_rank_in_platform
from agg
