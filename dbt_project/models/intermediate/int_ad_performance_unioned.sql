{#- Explicit UNION ALL: every staging model exposes the same column contract. -#}
{% set relations = [
    ref('stg_google_ads_ad_insights'),
    ref('stg_tiktok_ad_insights'),
    ref('stg_pinterest_ad_insights'),
] %}

{% for rel in relations %}
select
    platform, account_id, campaign_id, campaign_name, ad_group_id, ad_id,
    report_date, currency, spend, impressions, clicks, conversions,
    _batch_id, _ingested_at
from {{ rel }}
{% if not loop.last %}union all{% endif %}
{% endfor %}
