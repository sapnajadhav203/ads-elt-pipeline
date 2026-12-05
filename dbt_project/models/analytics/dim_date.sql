select
    d                                                   as date_day,
    extract(year from d)                                as year,
    extract(quarter from d)                             as quarter,
    extract(month from d)                               as month,
    format_date('%B', d)                                as month_name,
    date_trunc(d, week(monday))                         as week_start,
    extract(isoweek from d)                             as iso_week,
    format_date('%A', d)                                as day_name,
    extract(dayofweek from d) in (1, 7)                 as is_weekend
from unnest(generate_date_array(date '2025-01-01', date '2027-12-31')) as d
