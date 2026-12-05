{#- Dashboard-ready: weekly cross-platform comparison with WoW change and spend share. -#}
with weekly as (

    select
        date_trunc(report_date, week(monday))   as week_start,
        platform,
        sum(spend)                              as spend,
        sum(impressions)                        as impressions,
        sum(clicks)                             as clicks,
        sum(conversions)                        as conversions,
        count(distinct report_date)             as days_with_data
    from {{ ref('fct_ad_performance_daily') }}
    group by 1, 2

)

select
    week_start,
    platform,
    spend,
    impressions,
    clicks,
    conversions,
    days_with_data,
    days_with_data = 7                                          as is_complete_week,
    safe_divide(clicks, impressions)                            as ctr,
    safe_divide(spend, clicks)                                  as cpc,
    safe_divide(spend, impressions) * 1000                      as cpm,
    safe_divide(spend, conversions)                             as cpa,
    safe_divide(spend, sum(spend) over (partition by week_start))               as spend_share,
    safe_divide(
        spend - lag(spend) over (partition by platform order by week_start),
        lag(spend) over (partition by platform order by week_start)
    )                                                           as spend_wow_change
from weekly
