-- singular test: ad data must never be dated in the future
select *
from {{ ref('fct_ad_performance_daily') }}
where report_date > current_date()
