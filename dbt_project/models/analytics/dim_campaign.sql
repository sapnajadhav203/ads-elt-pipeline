{#- One row per platform x campaign, using the latest known name. -#}
with ranked as (

    select
        platform,
        campaign_id,
        campaign_name,
        report_date,
        spend,
        row_number() over (
            partition by platform, campaign_id order by report_date desc
        ) as _rn
    from {{ ref('int_ad_performance_unioned') }}

),

agg as (

    select
        platform,
        campaign_id,
        min(report_date)                    as first_seen_date,
        max(report_date)                    as last_seen_date,
        count(distinct report_date)         as active_days,
        sum(spend)                          as lifetime_spend
    from ranked
    group by platform, campaign_id

),

latest_name as (

    select platform, campaign_id, campaign_name
    from ranked
    where _rn = 1
    qualify row_number() over (partition by platform, campaign_id order by campaign_name) = 1

)

select
    {{ dbt_utils.generate_surrogate_key(['a.platform', 'a.campaign_id']) }} as campaign_key,
    a.platform,
    a.campaign_id,
    n.campaign_name,
    a.first_seen_date,
    a.last_seen_date,
    a.active_days,
    a.lifetime_spend
from agg a
join latest_name n
  on n.platform = a.platform and n.campaign_id = a.campaign_id
