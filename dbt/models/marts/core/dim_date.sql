-- One row per calendar day (2023-01-01..2027-12-31) with calendar attributes and the planning period role.
with d as (select date_day from {{ ref('metricflow_time_spine') }}),
cutoff as (select max(cutoff_on) as cutoff_on from {{ ref('stg_company') }})
select
  d.date_day,
  extract(year from d.date_day) as year,
  extract(quarter from d.date_day) as quarter,
  extract(month from d.date_day) as month_number,
  format_date('%B', d.date_day) as month_name,
  date_trunc(d.date_day, month) as month_start,
  date_trunc(d.date_day, isoweek) as iso_week_start,
  extract(isoweek from d.date_day) as iso_week,
  extract(dayofweek from d.date_day) as day_of_week,  -- 1 = Sunday
  format_date('%A', d.date_day) as day_name,
  extract(dayofweek from d.date_day) in (1, 7) as is_weekend,
  d.date_day <= c.cutoff_on as is_within_data,
  cm.period_role
from d
cross join cutoff c
left join {{ ref('stg_calendar_months') }} cm on cm.month = date_trunc(d.date_day, month)
